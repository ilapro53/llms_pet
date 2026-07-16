# Architecture Overview

## Purpose
Template project for experimenting with LLM AI gateways. Provides a modular set of services that can be selectively deployed.

## Layers

```
User → nginx LB (:4000)
           ├── aisix (primary) → etcd → upstream LLM
           └── aisix-2 (backup)

Syncer (separate container)
   ├── sync-providers.py    — reads Infisical → writes AISIX Admin API
   └── webhook-receiver.py  — :8082, triggered by Infisical webhooks

Infisical (:8081) — stores AIPROVIDER_* secrets + API keys
   ├── /aisix_ai_providers  — AIPROVIDER configs
   └── /aisix_keys          — API keys (plaintext)
```

## Service Dependencies

| Service | Depends On | Provides |
|---------|-----------|----------|
| aisix | etcd, infisical-backend | LLM proxy on :3000, admin API :3001 |
| aisix-2 | etcd, infisical-backend | LLM proxy on :3002 |
| etcd | — | Key-value store for AISIX config |
| syncer | aisix, infisical-backend | Webhook receiver on :8082, sync to AISIX |
| lb (nginx) | aisix, aisix-2 | Load balancer on :4000 |
| infisical-backend | infisical-db, infisical-redis | Secrets management UI/API on :8081 |
| infisical-db | — | PostgreSQL for Infisical (data in ./data/) |
| infisical-redis | — | Redis cache for Infisical |

## Sync Chain

```
Infisical webhook → syncer:8082
    ↓ delay (adaptive)
    sync-providers.py
    ↓ Infisical API v4 → /aisix_ai_providers, /aisix_keys
    AISIX Admin API → etcd
    ↓ etcd watch (live)
    aisix / aisix-2
```

## Adaptive Desync

```
delay = random(0, max(5, api_keys / TOKENS_PER_CLUSTER * 2))
```

## Networks
- `llms_pet_default` — main services (aisix, etcd, nginx)
- `llms_pet_infisical` — Infisical stack (backend, db, redis)
- AISIX containers connect to both networks
