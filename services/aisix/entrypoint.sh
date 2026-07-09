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

# Check if AISIX already has providers
HAS_PROVIDERS=$(curl -sf http://localhost:3001/admin/v1/provider_keys \
    -H "Authorization: Bearer ${AISIX_ADMIN_KEY:-admin-local-change-me}" 2>/dev/null | \
    python3 -c "import json,sys; d=json.load(sys.stdin); print(len(d)>0)" 2>/dev/null || echo "false")

sync_infisical() {
    python3 << 'PYEOF' 2>/dev/null || echo ""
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
}

if [ "$HAS_PROVIDERS" = "true" ]; then
    # Graceful: retry Infisical, fall back to existing config
    echo "[aisix-entrypoint] providers exist, trying to refresh from Infisical..."
    for attempt in 1 2 3; do
        TOKEN=$(sync_infisical)
        if [ -n "$TOKEN" ]; then
            echo "[aisix-entrypoint] authenticated (attempt $attempt), running sync..."
            infisical run \
                --domain "${INFISICAL_API_URL:-http://infisical-backend:8080/api}" \
                --token "$TOKEN" \
                --projectId "${INFISICAL_PROJECT_ID}" \
                --env "${INFISICAL_ENV:-dev}" \
                -- python3 /scripts/sync-providers.py || true
            break
        fi
        if [ $attempt -lt 3 ]; then
            echo "[aisix-entrypoint] Infisical unavailable, retrying in 5s... ($attempt/3)"
            sleep 5
        else
            echo "[aisix-entrypoint] Infisical unavailable after 3 attempts, keeping existing config"
        fi
    done
else
    # Fresh start: wait for Infisical (providers are required)
    echo "[aisix-entrypoint] no providers found, waiting for Infisical..."
    for attempt in 1 2 3 4 5 6; do
        TOKEN=$(sync_infisical)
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
        echo "[aisix-entrypoint] Infisical not ready, retrying in 10s... ($attempt/6)"
        sleep 10
    done
fi

echo "[aisix-entrypoint] AISIX running (PID $AISIX_PID)"
wait $AISIX_PID
