# AISIX

AI Gateway (Rust) by API7 (creators of Apache APISIX). etcd-backed configuration.

## Instances
- `aisix` — primary (`:3000` proxy, `:3001` admin)
- `aisix-2` — backup (`:3002` proxy, no admin exposed)

## Custom Image
`services/aisix/Dockerfile` — extends `api7/aisix:latest` with:
- Python 3 (for sync-providers.py)
- Infisical CLI (for `infisical run`)

## Entrypoint (`services/aisix/entrypoint.sh`)
1. If INFISICAL_CLIENT_ID set → get access token → `infisical run -- sync-providers.py`
2. Fallback to `python3 sync-providers.py` from env vars
3. Start `/usr/local/bin/aisix --config /etc/aisix/config.yaml`

## Config
- `configs/aisix.yaml` — admin key, proxy settings, etcd endpoints
- Env overrides: `AISIX_<UPPER>__<UPPER>` overlays on YAML

## Key Admin API Endpoints
| Method | Path | Purpose |
|--------|------|---------|
| POST | `/admin/v1/provider_keys` | Add upstream LLM provider |
| POST | `/admin/v1/models` | Create model linked to provider |
| POST | `/admin/v1/apikeys` | Create API key (SHA-256 hash) |
| GET | `/admin/v1/health` | Gateway health |
