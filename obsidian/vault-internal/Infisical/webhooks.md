# Webhooks

## Настройка

```
... > Administration > Settings > Webhooks → Add Webhook
```

Нужно **два вебхука** с одинаковым URL, разными путями:

| URL | Secret Path | Среда |
|-----|-------------|-------|
| `http://aisix.local:8082/webhook/update` | `/aisix_ai_providers` | dev |
| `http://aisix.local:8082/webhook/update` | `/aisix_keys` | dev |

## Ограничение

Infisical отправляет `secrets.modified` **только для изменений в том пути, который указан в настройках вебхука**. Sync-providers.py читает именно эти две папки, не корень.

## Адаптивный рассинхрон

`webhook-receiver.py` вычисляет случайную задержку перед синхронизацией:
```
delay = random(0, max(5, api_keys / TOKENS_PER_CLUSTER * 2))
```
`TOKENS_PER_CLUSTER` — scaling metric (дефолт 4000, переопределяется через Infisical).

## Проверка

- **Test** в UI — отправляет тестовый POST, проверяет что endpoint отвечает
- **Реальное изменение** — отправляет `secrets.modified`
- Infisical группирует: 4 ключа = 1 вебхук
