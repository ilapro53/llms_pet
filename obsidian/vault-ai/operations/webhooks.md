# Webhooks & Sync

## Infisical Webhook Limitations

Infisical webhooks **only fire for changes in the configured `secretPath`**:

| secretPath | Fire on root changes | Fire on /aisix_keys changes |
|-----------|---------------------|---------------------------|
| `/` | ✅ | ❌ |
| `/aisix_keys` | ❌ | ✅ |

Since sync-providers.py reads **both** folders on each run, we need **two webhooks** pointing to the same URL:

```
http://aisix.local:8082/webhook/update
  ├── secretPath: /           (AIPROVIDER secrets)
  └── secretPath: /aisix_keys  (API keys)
```

## Architecture

```
Infisical (secret change)
    │
    ├── webhook: / → POST /webhook/update
    │                  └── sync-providers.py
    │                       ├── root (AIPROVIDER → providers + models)
    │                       └── /aisix_keys (→ API keys in AISIX)
    │
    └── webhook: /aisix_keys → POST /webhook/update
                               └── sync-providers.py (same as above)
```

## Verification

- Test button in Infisical Webhook UI sends `{"event":"test"...}` — receiver responds "ok"
- Real change in root sends `{"event":"secrets.modified"...}` — fires webhook
- Real change in `/aisix_keys` does NOT fire webhook (without a dedicated webhook for that path)

## Webhook Receiver

Listens on `:8082`, started by AISIX entrypoint. Runs `sync-providers.py` synchronously on each POST.
