# Backup & Restore

## What to Backup
| Data | Path | Critical |
|------|------|----------|
| Infisical keys | `secrets/infisical.env` | YES — without ENCRYPTION_KEY, DB is unreadable |
| AISIX identity | `secrets/aisix.env` | Medium — recreatable via UI |
| Infisical DB | `data/infisical-db/pg/` | YES — all secrets |
| etcd data | `data/etcd/data/` | Low — recreated by sync-providers.py |

## Full Backup (Linux)
```bash
docker compose down
docker compose -f docker-compose.infisical.yml down
backup="backup-$(date +%F)"
mkdir -p "$backup"
cp -r secrets "$backup/secrets"
cp -r data/infisical-db/pg "$backup/pg"
cp -r data/etcd/data "$backup/etcd"
```

## Full Restore
```bash
docker compose down -v 2>/dev/null
docker compose -f docker-compose.infisical.yml down -v 2>/dev/null
cp -r "$backup/secrets" .
cp -r "$backup/pg" data/infisical-db/pg
cp -r "$backup/etcd" data/etcd/data
docker compose -f docker-compose.infisical.yml up -d
docker compose up -d
```

## Restore Without Backup
```bash
python3 scripts/setup-infisical.py --create
docker compose -f docker-compose.infisical.yml up -d
# register admin → create project → add secrets → create Machine Identity → fill secrets/aisix.env
docker compose up -d
```
