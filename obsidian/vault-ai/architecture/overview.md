# Architecture Overview

## Purpose
Template project for experimenting with LLM AI gateways. Provides a modular set of services that can be selectively deployed.

## Layers

```
User → nginx LB (:4000)
          ├── aisix (primary) → etcd → upstream LLM
          └── aisix-2 (backup)
          
Bifrost (:8080) — standalone AI gateway (alternative to AISIX)

Infisical (:8081) — manages AIPROVIDER_* secrets, feeds into AISIX via sync
```

## Service Dependencies

| Service | Depends On | Provides |
|---------|-----------|----------|
| aisix | etcd, infisical-backend | LLM proxy on :3000, admin API :3001 |
| aisix-2 | etcd, infisical-backend | LLM proxy on :3002 |
| etcd | — | Key-value store for AISIX config |
| lb (nginx) | aisix, aisix-2 | Load balancer on :4000 |
| bifrost | — | Alternative AI gateway on :8080 |
| infisical-backend | infisical-db, infisical-redis | Secrets management UI/API on :8081 |
| infisical-db | — | PostgreSQL for Infisical (data in ./data/) |
| infisical-redis | — | Redis cache for Infisical |

## Networks
- `llms_pet_default` — main services (aisix, etcd, bifrost, nginx)
- `llms_pet_infisical` — Infisical stack (backend, db, redis)
- AISIX containers connect to both networks
