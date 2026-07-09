# Docker Compose

## Main stack (`docker-compose.yml`)
```yaml
services:
  bifrost:   maximhq/bifrost:latest  — :8080
  aisix:     build ./services/aisix — :3000, :3001
  etcd:      quay.io/coreos/etcd:v3.5.15 — :2379
  aisix-2:   build ./services/aisix — :3002
  lb:        nginx:alpine — :4000 (load balancer)
```

## Infisical stack (`docker-compose.infisical.yml`)
```yaml
services:
  infisical-backend:  infisical/infisical:latest  — :8081
  infisical-db:       postgres:14-alpine
  infisical-redis:    redis:7-alpine
```

## Quick Commands
```bash
# Start everything
docker compose -f docker-compose.infisical.yml up -d
docker compose up -d

# Stop everything
docker compose down
docker compose -f docker-compose.infisical.yml down

# Wipe volumes (data in ./data/ survives)
docker compose down -v
docker compose -f docker-compose.infisical.yml down -v

# Rebuild custom images
docker compose build aisix aisix-2
docker compose build etcd  # only if using etcd-secure
```

## История: env-файлы

В сессии `session-ses_0be8.md` была временная inconsistency: `aisix` и `aisix-2` 
читали разные env-файлы (осталось после неудачного edit в сессии). Исправлено 
коммитами `75f47e1` и `a5a577a` — теперь оба используют `secrets/aisix.env`.

## Envoy AI Gateway
Закомментирован в `docker-compose.yml`. Требует Kubernetes (Envoy Gateway CRDs).
Репозиторий: https://github.com/envoyproxy/ai-gateway. Папка в vault-internal создана,
но сервис не развёрнут.

## Networks
- Both compose files share `llms_pet_default` by default
- Infisical creates `llms_pet_infisical`
- AISIX containers join both networks to reach infisical-backend
