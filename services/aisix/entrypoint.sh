#!/bin/sh
set -eu

CONFIG_PATH="${AISIX_CONFIG_PATH:-/etc/aisix/config.yaml}"
unset AISIX_CONFIG_PATH

# Start AISIX in background
echo "[aisix-entrypoint] starting aisix server..."
/usr/local/bin/aisix --config "$CONFIG_PATH" &
AISIX_PID=$!

# Wait for AISIX admin API to be ready
echo "[aisix-entrypoint] waiting for AISIX to be ready..."
for i in $(seq 1 30); do
    if curl -sf http://localhost:3001/admin/v1/health -H "Authorization: Bearer ${AISIX_ADMIN_KEY:-admin-local-change-me}" >/dev/null 2>&1; then
        echo "[aisix-entrypoint] AISIX ready"
        break
    fi
    sleep 1
done

# Retry Infisical sync 3 times.
for attempt in 1 2 3; do
    # Try service token first, then Machine Identity
    TOKEN="${INFISICAL_SERVICE_TOKEN:-}"
    if [ -z "$TOKEN" ]; then
        TOKEN=$(python3 << 'PYEOF' 2>/dev/null || echo ""
import json, urllib.request, os
try:
    body = json.dumps({
        "clientId": os.environ["INFISICAL_CLIENT_ID"],
        "clientSecret": os.environ["INFISICAL_CLIENT_SECRET"]
    }).encode()
    url = os.environ.get("INFISICAL_API_URL", "http://infisical-backend:8080/api") + "/v1/auth/universal-auth/login"
    r = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    resp = json.loads(urllib.request.urlopen(r, timeout=10).read())
    print(resp["accessToken"])
except Exception:
    pass
PYEOF
)
    fi
    if [ -n "$TOKEN" ]; then
        echo "[aisix-entrypoint] authenticated, running sync..."
        infisical run \
            --domain "${INFISICAL_API_URL:-http://infisical-backend:8080/api}" \
            --token "$TOKEN" \
            --projectId "${INFISICAL_PROJECT_ID}" \
            --env "${INFISICAL_ENV:-dev}" \
            -- python3 /scripts/sync-providers.py || true
        break
    fi
    if [ $attempt -lt 3 ]; then
        echo "[aisix-entrypoint] Infisical unavailable, retrying in 10s... ($attempt/3)"
        sleep 10
    else
        echo "[aisix-entrypoint] Infisical unavailable after 3 attempts, continuing with current config"
    fi
done

# Start webhook receiver (for Infisical secret change notifications)
echo "[aisix-entrypoint] starting webhook receiver..."
python3 /scripts/webhook-receiver.py &
WEBHOOK_PID=$!

echo "[aisix-entrypoint] AISIX running (PID $AISIX_PID), webhook (PID $WEBHOOK_PID)"
wait $AISIX_PID $WEBHOOK_PID
