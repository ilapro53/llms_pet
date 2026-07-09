# Secrets Flow

## Boot Sequence

```
1. secrets/infisical.env (on host) → Infisical bootstrap (ENCRYPTION_KEY, AUTH_SECRET, PG creds)
2. Infisical starts → user registers admin → creates project "AI Keys"
3. User adds AIPROVIDER__* secrets to Infisical via UI
4. Machine Identity created → credentials saved to secrets/aisix.env
5. AISIX starts → entrypoint runs sync-providers.py → Infisical API → AIPROVIDER vars → AISIX Admin API
```

## File Separation

| File | Git | Contains |
|------|-----|----------|
| `secrets/infisical.env` | ignored | ENCRYPTION_KEY, AUTH_SECRET, POSTGRES_USER/PASS, DB_CONNECTION_URI |
| `secrets/aisix.env` | ignored | INFISICAL_CLIENT_ID, INFISICAL_CLIENT_SECRET, INFISICAL_PROJECT_ID |
| `configs/infisical.conf.env` | in git | NODE_ENV, SITE_URL, POSTGRES_HOST/PORT/DB, REDIS_URL |

## AIPROVIDER Naming Convention
```
AIPROVIDER__<NAME>_API_BASE    = https://...
AIPROVIDER__<NAME>_API_KEY     = sk-...
AIPROVIDER__<NAME>_ADAPTER     = openai | anthropic | bedrock | ...
AIPROVIDER__<NAME>_MODELS      = model1,model2,model3
```
Provider name (`<NAME>`) can contain underscores (e.g. `OPENCODE_GO`).

## Recovery
- Without `secrets/infisical.env` → Infisical won't decrypt its DB
- Without `secrets/aisix.env` → AISIX can't fetch secrets → providers must be created manually
- Without both → full re-setup via `python3 scripts/setup-infisical.py --create`
