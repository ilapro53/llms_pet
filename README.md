# LLM Pet Project

Тестовая сборка-шаблон для экспериментов с LLM-сервисами.

Репозиторий — заготовка, из которой можно быстро поднять нужный AI-сервис в Docker,
удалив лишнее. Поднимай что нужно, убирай что нет.

## AI Gateway

| Сервис | Стек | Порт | Конфиг |
|--------|------|------|--------|
| **Bifrost** (maximhq) | Go | `:8080` | Web UI |
| **AISIX** (api7) | Rust | `:3000` / `:3001` | Admin API / etcd |

### Bifrost

AI Gateway от maximhq. OpenAI-совместимый API для 23+ провайдеров, Web UI,
автоматический failover, балансировка, semantic caching.

```bash
docker compose up -d bifrost
open http://localhost:8080
```

### AISIX

Rust-native AI Gateway от создателей Apache APISIX. etcd-backed конфигурация,
OpenAI + Anthropic wire format, роутинг, guardrails, rate limits.

```bash
docker compose up -d aisix etcd
# Admin API: http://localhost:3001
# Proxy:     http://localhost:3000
```

### Envoy AI Gateway (envoyproxy)

K8s-native, требует Kubernetes с Envoy Gateway CRDs. В чистом Docker не
запускается. [Репозиторий](https://github.com/envoyproxy/ai-gateway)

## Быстрый старт

```bash
# Запустить все gateways
docker compose up -d

# Или только нужный
docker compose up -d bifrost
```

## Принципы

Основные принципы проекта описаны в [`ZEN.md`](ZEN.md). Кратко:

- Провайдер LLM — деталь реализации, код не должен от него зависеть
- Промпты — это код: версионируй, тестируй, храни отдельно
- Кешируй всё, логируй всё, считай стоимость каждого запроса
- Проект должен работать без внешних API-ключей (локальные модели для dev)
- Graceful degradation: сервис не падает с 500 из-за внешних зависимостей
