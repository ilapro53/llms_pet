# Scripts

## `scripts/setup-infisical.py`
Generate Infisical bootstrap secrets.
```bash
# Interactive (asks for each field, default = random)
python3 scripts/setup-infisical.py

# Non-interactive
python3 scripts/setup-infisical.py --create
python3 scripts/setup-infisical.py -c -e <key> -a <secret>
```
Flags: `-e` ENCRYPTION_KEY, `-a` AUTH_SECRET, `-u` PG_USER, `-p` PG_PASSWORD

## `scripts/sync-providers.py`
Sync AIPROVIDER configs and API keys from Infisical to AISIX.

Two modes:
1. **Via Infisical CLI** (`infisical run`): injects AIPROVIDER_* env vars → sync-providers reads them
2. **Via Infisical API** (standalone): fetches from `/aisix_ai_providers` and `/aisix_keys` folders

On each run:
- Reads AIPROVIDER provider configs → creates/updates in AISIX
- Reads API keys from `/aisix_keys` → hashes → creates/updates/deletes in AISIX
- Uses Infisical v4 API (`projectId`, not `workspaceId`)

```bash
# Via Infisical CLI
infisical run -- python3 scripts/sync-providers.py

# Standalone (uses INFISICAL_CLIENT_ID from env)
python3 scripts/sync-providers.py
```

## `scripts/webhook-receiver.py`
HTTP server listening on `:8082`. Receives Infisical webhooks and runs sync-providers.py.

Adaptive desync: calculates random delay based on number of AISIX API keys and `TOKENS_PER_CLUSTER` (default 4000):

```
delay = random(0, max(5, api_keys / TOKENS_PER_CLUSTER * 2))
```

Started by AISIX entrypoint after AISIX server is ready.

## entrypoint (`services/aisix/entrypoint.sh`)
1. Start AISIX in background
2. Wait for healthcheck (`:3001`)
3. Authenticate to Infisical → `infisical run -- sync-providers.py` (3 retries × 10s)
4. Start webhook-receiver.py in background
5. Wait for AISIX + webhook PIDs
