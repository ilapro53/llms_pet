# Secrets Flow

## Boot Sequence

```
1. secrets/infisical.env (on host) → Infisical bootstrap (ENCRYPTION_KEY, AUTH_SECRET, PG creds)
2. Infisical starts → user registers admin → creates project "AI Keys"
3. User creates folders:
   - /aisix_ai_providers → AIPROVIDER__* secrets (provider configs)
   - /aisix_keys        → API keys (plaintext, hashed on sync)
4. Machine Identity created → credentials saved to secrets/aisix.env
5. AISIX starts:
   a. Start AISIX server (background)
   b. Wait for healthcheck
   c. Sync: authenticate to Infisical → fetch /aisix_ai_providers → create providers + models
   d. Fetch /aisix_keys → hash values → create API keys in AISIX
6. Syncer starts:
   a. Start webhook-receiver on :8082
```

## Infisical Folder Structure

| Folder | Contents |
|--------|----------|
| `/aisix_ai_providers` | AIPROVIDER__\<NAME\>_API_BASE, _API_KEY, _ADAPTER, _MODELS |
| `/aisix_keys` | Plaintext API keys (any name), hashed on sync |
| `/` (root) | TOKENS_PER_CLUSTER (scaling metric, optional) |

## File Separation

| File | Git | Contains |
|------|-----|----------|
| `secrets/infisical.env` | ignored | ENCRYPTION_KEY, AUTH_SECRET, POSTGRES_USER/PASS, DB_CONNECTION_URI |
| `secrets/aisix.env` | ignored | INFISICAL_CLIENT_ID, INFISICAL_CLIENT_SECRET, INFISICAL_PROJECT_ID |
| `configs/infisical.conf.env` | in git | NODE_ENV, SITE_URL, POSTGRES_HOST/PORT/DB, REDIS_URL, ALLOW_INTERNAL_IP_CONNECTIONS |

## AIPROVIDER Naming Convention
```
AIPROVIDER__<NAME>_API_BASE    = https://...
AIPROVIDER__<NAME>_API_KEY     = sk-...
AIPROVIDER__<NAME>_ADAPTER     = openai | anthropic | bedrock | ...
AIPROVIDER__<NAME>_MODELS      = model1,model2,model3
```
Provider name (`<NAME>`) can contain underscores (e.g. `OPENCODE_GO`).

## Sync Flow (runtime)
```
Infisical (secret change)
    │
    ├── webhook: /aisix_ai_providers → syncer:8082
    │                                    └── delay → sync-providers.py
    │                                             ├── Infisical API → /aisix_ai_providers
    │                                             │                → AISIX Admin API → etcd
    │                                             └── Infisical API → /aisix_keys
    │                                                              → AISIX Admin API → etcd
    │
    └── webhook: /aisix_keys → (same path, same logic)

etcd watch (live) → aisix / aisix-2 pick up changes automatically
```

## Recovery
- Without `secrets/infisical.env` → Infisical won't decrypt its DB
- Without `secrets/aisix.env` → AISIX can't fetch secrets → providers must be created manually
- Without both → full re-setup via `python3 scripts/setup-infisical.py --create`
