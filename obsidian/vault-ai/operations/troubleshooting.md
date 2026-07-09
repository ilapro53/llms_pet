# Troubleshooting

## AISIX won't start
Check logs: `docker logs aisix`
- `etcd watch failed` — etcd not ready yet, AISIX retries
- `auth failed, skipping sync` — can't reach Infisical, AISIX starts anyway
- `sync failed` — no AIPROVIDER vars found, providers not created

## etcd unhealthy
```bash
docker exec aisix-etcd etcdctl endpoint health
```
If unhealthy:
- Restart: `docker compose restart etcd`
- Wipe data: `docker compose stop etcd && rm -rf data/etcd/data/* && docker compose start etcd`

## Infisical won't start
- `Unsupported state or unable to authenticate data` — ENCRYPTION_KEY mismatch
  → Restore correct `secrets/infisical.env` or wipe PG: `rm -rf data/infisical-db/pg/*`
- `connect ECONNREFUSED` — PostgreSQL not ready yet, Infisical retries

## AISIX LB returns 401
API key missing in etcd after wipe. Create one:
```bash
python3 -c "
import json, urllib.request
h = {'Authorization':'Bearer admin-local-change-me','Content-Type':'application/json'}
b = json.dumps({'key_hash':'<sha256-of-test-key>','allowed_models':['deepseek-v4-flash']}).encode()
r = urllib.request.Request('http://localhost:3001/admin/v1/apikeys', data=b, headers=h)
print(json.loads(urllib.request.urlopen(r).read()))
"
```

## Can't reach infisical-backend from AISIX
- Check networks: AISIX should be on `llms_pet_infisical` network
- URL should use port 8080 (container port, not 8081 host port)
- Test: `docker exec aisix curl http://infisical-backend:8080/api/v1/health`
