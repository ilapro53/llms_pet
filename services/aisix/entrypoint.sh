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

# Run sync-providers if Infisical credentials are available
if command -v infisical >/dev/null 2>&1 && \
   [ -n "${INFISICAL_CLIENT_ID:-}" ] && \
   [ -n "${INFISICAL_CLIENT_SECRET:-}" ]; then
    echo "[aisix-entrypoint] fetching secrets from Infisical..."

    TOKEN=$(python3 -c "
import json, urllib.request, os
try:
    body = json.dumps({
        'clientId': os.environ['INFISICAL_CLIENT_ID'],
        'clientSecret': os.environ['INFISICAL_CLIENT_SECRET']
    }).encode()
    url = os.environ.get('INFISICAL_API_URL', 'http://infisical-backend:8080/api') + '/v1/auth/universal-auth/login'
    r = urllib.request.Request(url, data=body, headers={'Content-Type': 'application/json'})
    resp = json.loads(urllib.request.urlopen(r, timeout=10).read())
    print(resp['accessToken'])
except Exception:
    pass
" 2>/dev/null || echo "")

    if [ -n "$TOKEN" ]; then
        echo "[aisix-entrypoint] authenticated, running sync..."
        infisical run \
            --domain "${INFISICAL_API_URL:-http://infisical-backend:8080/api}" \
            --token "$TOKEN" \
            --projectId "${INFISICAL_PROJECT_ID}" \
            --env "${INFISICAL_ENV:-dev}" \
            -- python3 /scripts/sync-providers.py || \
            echo "[aisix-entrypoint] sync failed (non-fatal)"
    else
        echo "[aisix-entrypoint] auth failed, skipping sync"
    fi
elif command -v python3 >/dev/null 2>&1; then
    echo "[aisix-entrypoint] running sync-providers from env..."
    python3 /scripts/sync-providers.py || true
fi

# Keep AISIX in foreground
echo "[aisix-entrypoint] AISIX running (PID $AISIX_PID)"
wait $AISIX_PID
