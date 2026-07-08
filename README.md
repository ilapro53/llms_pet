# LLM Pet Project

Тестовая сборка-шаблон для экспериментов с LLM-сервисами.

Репозиторий — заготовка, из которой можно быстро поднять нужный AI-сервис в Docker,
удалив лишнее.

## Сервисы

| Сервис | Описание | Порты |
|--------|----------|-------|
| **AISIX** (api7) | AI Gateway на Rust, etcd-backed | `:3001` admin, `:4000` LB |
| **Bifrost** (maximhq) | AI Gateway на Go, Web UI | `:8080` |
| **etcd** | Распределённое хранилище конфигов | `:2379` |
| **nginx** | Балансировщик для AISIX (active-passive) | `:4000` |

## AISIX

Rust-native AI Gateway от создателей Apache APISIX. etcd-backed конфигурация,
OpenAI + Anthropic wire format, роутинг, guardrails, rate limits.

Два инстанса: `aisix` (primary) и `aisix-2` (backup). Через nginx на `:4000`:

```
:4000 → nginx → aisix (primary) → etcd → upstream LLM
              └→ aisix-2 (backup)
```

```bash
# Запустить
docker compose up -d aisix aisix-2 etcd lb

# Настроить провайдера и модель (см. project-skills/aisix-admin/SKILL.md)
```

### Настройка через Admin API

После запуска:

```bash
# 1. Создать провайдера (upstream LLM)
curl -X POST http://localhost:3001/admin/v1/provider_keys \
  -H "Authorization: Bearer admin-local-change-me" \
  -d '{"display_name":"my-llm","api_base":"https://...","adapter":"openai","secret":"sk-..."}'

# 2. Создать модель
curl -X POST http://localhost:3001/admin/v1/models \
  -H "Authorization: Bearer admin-local-change-me" \
  -d '{"display_name":"my-model","provider":"openai","model_name":"gpt-4","provider_key_id":"<id>"}'

# 3. Создать API-ключ (SHA-256 хэш)
curl -X POST http://localhost:3001/admin/v1/apikeys \
  -H "Authorization: Bearer admin-local-change-me" \
  -d '{"key_hash":"<sha256>","allowed_models":["my-model"]}'
```

Полный гайд — в [project-skills/aisix-admin/SKILL.md](project-skills/aisix-admin/SKILL.md).

## Bifrost

AI Gateway от maximhq. OpenAI-совместимый API для 23+ провайдеров, Web UI,
автоматический failover, балансировка, semantic caching.

```bash
docker compose up -d bifrost
open http://localhost:8080
```

## Envoy AI Gateway

K8s-native, требует Kubernetes с Envoy Gateway CRDs.
[Репозиторий](https://github.com/envoyproxy/ai-gateway)

## Структура

```
llms_pet/
├── ZEN.md
├── README.md
├── docker-compose.yml
├── configs/
│   ├── aisix.yaml          # Конфиг AISIX (etcd, proxy, admin)
│   └── nginx-lb.conf       # Балансировщик для AISIX
├── project-skills/
│   └── aisix-admin/
│       └── SKILL.md        # Гайд по настройке AISIX
└── .gitignore
```

## Принципы

Основные принципы проекта описаны в [`ZEN.md`](ZEN.md). Кратко:

- Провайдер LLM — деталь реализации, код не должен от него зависеть
- Промпты — это код: версионируй, тестируй, храни отдельно
- Кешируй всё, логируй всё, считай стоимость каждого запроса
- Graceful degradation: сервис не падает с 500 из-за внешних зависимостей
