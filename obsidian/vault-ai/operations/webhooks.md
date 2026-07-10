# Webhooks & Sync

## Infisical Webhook Limitations

Infisical webhooks **only fire for changes in the configured `secretPath`**.  
Sync-providers.py reads from `/aisix_ai_providers` (not root `/`), so we need:

| secretPath | Fire on changes |
|-----------|----------------|
| `/aisix_ai_providers` | ✅ AIPROVIDER configs |
| `/aisix_keys` | ✅ API keys |

## Current Setup

Two webhooks pointing to the same URL:

```
http://aisix.local:8082/webhook/update
  ├── secretPath: /aisix_ai_providers  (AIPROVIDER → providers + models)
  └── secretPath: /aisix_keys          (API keys in AISIX)
```

## Adaptive Desync

To avoid thundering-herd when multiple clusters receive the same webhook,
webhook-receiver.py applies a random delay:

```python
delay = random(0, max(5, api_keys / TOKENS_PER_CLUSTER * 2))
```

`TOKENS_PER_CLUSTER` is configured via Infisical secret (root `/`, default 4000).

## Architecture

```
Infisical (secret change)
    │
    ├── webhook: /aisix_ai_providers → POST /webhook/update
    │                                    └── delay → sync-providers.py
    │
    └── webhook: /aisix_keys → POST /webhook/update (same)
                                         └── delay → sync-providers.py
```

## Verification

- Test button in Infisical Webhook UI — receiver responds "ok"
- Real change sends `{"event":"secrets.modified"...}` — fires sync correctly
- Infisical groups batch changes (4 keys = 1 webhook)

## Webhook Receiver

- Listens on `:8082`, started by AISIX entrypoint after server is ready
- Runs sync-providers.py synchronously on each POST
- Returns 200 immediately, then processes sync with delay
