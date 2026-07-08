---
name: aisix-admin
description: Use when configuring AISIX AI Gateway — adding provider keys (OpenAI/Anthropic/Bedrock/etc.), creating models, managing API keys, checking health, or testing the proxy. Admin API runs on :3001 with Bearer admin key. Proxy runs on :3000.
---

# AISIX Admin — настройка AI Gateway

AISIX — Rust-native AI Gateway от создателей Apache APISIX. Конфигурация
хранится в etcd, управляется через Admin API (`:3001`).

## Базовые эндпоинты

| Метод | Путь | Описание |
|-------|------|----------|
| `GET` | `/admin/v1/health` | Статус шлюза |
| `GET` | `/admin/v1/provider_keys` | Список провайдеров |
| `POST` | `/admin/v1/provider_keys` | Создать провайдера |
| `GET` | `/admin/v1/models` | Список моделей |
| `POST` | `/admin/v1/models` | Создать модель |
| `GET` | `/admin/v1/apikeys` | Список API-ключей |
| `POST` | `/admin/v1/apikeys` | Создать API-ключ |
| `POST` | `/admin/v1/apikeys/{id}/rotate` | Ротация ключа |

Админ-ключ передаётся в заголовке: `Authorization: Bearer <admin-key>`

## 1. Создать провайдера (upstream LLM)

Провайдер — это учётные данные upstream API (OpenAI, Anthropic и т.д.).

```bash
curl -s -X POST http://localhost:3001/admin/v1/provider_keys \
  -H "Authorization: Bearer ADMIN_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "display_name": "my-llm",
    "provider": "",
    "api_base": "https://api.example.com/v1/",
    "adapter": "openai",
    "secret": "sk-..."
  }'
```

Параметры:
- `display_name` — уникальное имя (обязательно)
- `adapter` — протокол: `openai`, `anthropic`, `bedrock`, `vertex`, `azure-openai`
- `api_base` — URL upstream (обязателен для кастомных эндпоинтов)
- `provider` — вендор для телеметрии (можно оставить пустым)
- `secret` — API-ключ upstream

Ответ: `{"id": "...", "value": {...}, "revision": 1}`

Сохрани `id` — он понадобится для модели.

## 2. Создать модель

Модель привязывается к провайдеру через `provider_key_id`.

```bash
curl -s -X POST http://localhost:3001/admin/v1/models \
  -H "Authorization: Bearer ADMIN_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "display_name": "deepseek-v4-flash",
    "provider": "openai",
    "model_name": "deepseek-v4-flash",
    "provider_key_id": "<provider-key-id>"
  }'
```

Параметры:
- `display_name` — имя модели, которое будут указывать клиенты в запросах
- `provider` — минимум 1 символ (например `"openai"`), обязательное поле
- `model_name` — имя модели, которое отправляется upstream
- `provider_key_id` — ID провайдера из шага 1

Опционально: `timeout`, `stream_timeout`, `rate_limit`, `cost`, `cooldown`.

## 3. Создать API-ключ для клиентов

AISIX требует SHA-256 хэш ключа. Вычислить хэш:

```bash
python3 -c "import hashlib; print(hashlib.sha256(b'my-plaintext-key').hexdigest())"
```

Создать ключ:

```bash
curl -s -X POST http://localhost:3001/admin/v1/apikeys \
  -H "Authorization: Bearer ADMIN_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "key_hash": "<sha256-hex>",
    "allowed_models": ["model-name"]
  }'
```

Поля ключа: `key_hash` (обязательно), `allowed_models`, `rate_limit`,
`allowed_tools`, `allowed_agents`, `expires_at`, `disabled`.

Клиент использует plaintext-ключ в запросах:
```bash
curl http://localhost:3000/v1/chat/completions \
  -H "Authorization: Bearer my-plaintext-key" \
  -H "Content-Type: application/json" \
  -d '{"model":"my-model","messages":[{"role":"user","content":"Hello"}]}'
```

## 4. Проверить статус

```bash
# Здоровье шлюза
curl -s http://localhost:3001/admin/v1/health \
  -H "Authorization: Bearer ADMIN_KEY"

# Статус моделей (runtime)
curl -s http://localhost:3001/admin/v1/models/status \
  -H "Authorization: Bearer ADMIN_KEY"

# Liveness
curl -s http://localhost:3000/livez

# Readiness
curl -s http://localhost:3000/readyz
```

## 5. Удалить ресурсы

```bash
curl -s -X DELETE http://localhost:3001/admin/v1/models/<id> \
  -H "Authorization: Bearer ADMIN_KEY"

curl -s -X DELETE http://localhost:3001/admin/v1/provider_keys/<id> \
  -H "Authorization: Bearer ADMIN_KEY"

curl -s -X DELETE http://localhost:3001/admin/v1/apikeys/<id> \
  -H "Authorization: Bearer ADMIN_KEY"
```

## Типичные ошибки

| Ошибка | Причина | Решение |
|--------|---------|---------|
| `invalid_api_key` | Неверный хэш ключа | Хэшируй через `python3 -c "import hashlib; print(hashlib.sha256(b'key').hexdigest())"`, не через `certutil` |
| `schema validation failed at /provider` | `provider` пустой | Укажи хотя бы `"openai"` |
| `duplicate display_name` | Имя уже занято | Проверь список `GET /admin/v1/...` |
| upstream 502 | Неверный `api_base` или `secret` | Проверь URL и ключ провайдера |
| `model not found` (404) | Модель не создана или not allowed для ключа | Проверь `allowed_models` у API-ключа |

## Скрипт быстрой настройки

Для быстрого старта с нуля (замени ADMIN_KEY, URL, SECRET, MODEL):

```bash
ADMIN_KEY="admin-local-change-me"
PROVIDER_NAME="my-provider"
API_BASE="https://api.example.com/v1/"
SECRET="sk-..."
MODEL_NAME="gpt-4"

# 1. Создать провайдера
PK_ID=$(curl -s -X POST http://localhost:3001/admin/v1/provider_keys \
  -H "Authorization: Bearer $ADMIN_KEY" \
  -H "Content-Type: application/json" \
  -d "{\"display_name\": \"$PROVIDER_NAME\", \"provider\": \"\", \"api_base\": \"$API_BASE\", \"adapter\": \"openai\", \"secret\": \"$SECRET\"}" \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")

# 2. Создать модель
curl -s -X POST http://localhost:3001/admin/v1/models \
  -H "Authorization: Bearer $ADMIN_KEY" \
  -H "Content-Type: application/json" \
  -d "{\"display_name\": \"$MODEL_NAME\", \"provider\": \"openai\", \"model_name\": \"$MODEL_NAME\", \"provider_key_id\": \"$PK_ID\"}"

# 3. Создать API-клиент
KEY_HASH=$(python3 -c "import hashlib; print(hashlib.sha256(b'test-key').hexdigest())")
curl -s -X POST http://localhost:3001/admin/v1/apikeys \
  -H "Authorization: Bearer $ADMIN_KEY" \
  -H "Content-Type: application/json" \
  -d "{\"key_hash\": \"$KEY_HASH\", \"allowed_models\": [\"$MODEL_NAME\"]}"

echo "Done. Test: curl http://localhost:3000/v1/chat/completions -H 'Authorization: Bearer test-key' ..."
```
