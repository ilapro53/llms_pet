# AISIX

AI Gateway (Rust) by API7 (creators of Apache APISIX). etcd-backed configuration.

## Instances
- `aisix` — primary (`:3000` proxy, `:3001` admin)
- `aisix-2` — backup (`:3002` proxy, no admin exposed)

## Custom Image
`services/aisix/Dockerfile` — extends `api7/aisix:latest` with:
- Python 3 (for sync-providers.py, webhook-receiver.py)
- Infisical CLI (for `infisical run`)

## Entrypoint (`services/aisix/entrypoint.sh`)
1. Start AISIX server in background
2. Wait for AISIX admin API to be healthy (poll up to 30s)
3. Authenticate to Infisical → `infisical run -- sync-providers.py` (3 retries, 10s apart)
4. Start **webhook-receiver.py** in background (`:8082`)
5. Wait for AISIX + webhook PIDs

## Config
- `configs/aisix.yaml` — admin key, proxy settings, etcd endpoints
- `secrets/aisix.env` — Infisical Machine Identity credentials (gitignored)

## Key Admin API Endpoints
| Method | Path | Purpose |
|--------|------|---------|
| POST | `/admin/v1/provider_keys` | Add upstream LLM provider |
| POST | `/admin/v1/models` | Create model linked to provider |
| POST | `/admin/v1/apikeys` | Create API key (SHA-256 hash) |
| GET | `/admin/v1/health` | Gateway health |
