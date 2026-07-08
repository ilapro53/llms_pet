#!/bin/sh
set -eu

CONFIG_PATH="${AISIX_CONFIG_PATH:-/etc/aisix/config.yaml}"

# Sync providers from Infisical if Python is available
if command -v python3 >/dev/null 2>&1; then
    echo "[aisix-entrypoint] running sync-providers..."
    if python3 /scripts/sync-providers.py; then
        echo "[aisix-entrypoint] sync done"
    else
        echo "[aisix-entrypoint] sync failed (non-fatal)"
    fi
else
    echo "[aisix-entrypoint] python3 not found, skipping sync"
fi

# AISIX_CONFIG_PATH is ours, not the binary's — unset before exec
unset AISIX_CONFIG_PATH

exec /usr/local/bin/aisix --config "$CONFIG_PATH"
