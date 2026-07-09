# Webhooks

## Настройка

```
... > Administration > Settings > Webhooks → Add Webhook
```

Нужно **два вебхука** с одинаковым URL, разными путями:

| URL | Secret Path | Среда |
|-----|-------------|-------|
| `http://aisix.local:8082/webhook/update` | `/` | dev |
| `http://aisix.local:8082/webhook/update` | `/aisix_keys` | dev |

## Ограничение

Infisical отправляет `secrets.modified` **только для изменений в том пути, который указан в настройках вебхука**. Изменения в подпапках (`/aisix_keys`) не триггерят вебхук с `secretPath=/`.

## Проверка

- **Test** в UI — отправляет тестовый POST на URL, проверяет что endpoint отвечает
- **Реальное изменение** — отправляет `{"event":"secrets.modified",...}` для настроенного пути
