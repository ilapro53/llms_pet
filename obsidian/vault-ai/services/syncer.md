# Syncer

Webhook receiver + sync service. Receives Infisical webhooks and syncs secrets to AISIX.

## Container
- `aisix-syncer` — single instance, webhook receiver on `:8082`

## Image
`services/syncer/Dockerfile` — Python 3.11-slim with Infisical CLI

## Scripts
- `sync-providers.py` — reads Infisical → writes AISIX Admin API
- `webhook-receiver.py` — HTTP server on `:8082`, triggered by Infisical webhooks

## Sync Flow
```
Infisical webhook → webhook-receiver:8082
    ↓ delay (adaptive)
    sync-providers.py
    ↓ Infisical API v4 → /aisix_ai_providers, /aisix_keys
    AISIX Admin API → etcd
    ↓ etcd watch (live)
    aisix / aisix-2
```

## Cleanup Mode
Sync always cleans up: removes providers/models/keys from AISIX that are not in Infisical.

## Config
- `secrets/aisix.env` — Infisical Machine Identity credentials (gitignored)
- `AISIX_ADMIN_URL` — AISIX admin API URL (default: `http://aisix:3001`)
