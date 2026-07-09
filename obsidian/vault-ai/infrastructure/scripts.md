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
Sync AIPROVIDER_* from env vars to AISIX via Admin API.
```bash
# Via Infisical CLI
infisical run -- python3 scripts/sync-providers.py

# Direct env vars
export AIPROVIDER__OPENCODE_GO_API_BASE=...
python3 scripts/sync-providers.py
```
Creates/updates: provider keys + models in AISIX. Reads `AIPROVIDER__<NAME>_<FIELD>` pattern.

## startup (entrypoint)
`services/aisix/entrypoint.sh` — runs sync-providers on every AISIX start.
- If INFISICAL_CLIENT_ID set → auth via Machine Identity → `infisical run`
- Else → `python3 sync-providers.py` (reads process env)
- Non-fatal on failure (AISIX starts regardless)
