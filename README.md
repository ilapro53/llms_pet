# LLM Pet Project

Тестовая сборка-шаблон для экспериментов с LLM-сервисами.

Репозиторий — заготовка, из которой можно быстро поднять нужный AI-сервис в Docker,
удалив лишнее. Поднимай что нужно, убирай что нет.

## Сервисы

- **Bifrost** — AI Gateway на Go от maximhq. Единый OpenAI-совместимый API для 23+
  провайдеров, Web UI, автоматический failover, балансировка, semantic caching.

## Быстрый старт

```bash
# 1. Запустить Bifrost
docker compose up -d

# 2. Открыть Web UI
open http://localhost:8080

# 3. Сделать запрос
curl http://localhost:8080/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model": "openai/gpt-4o-mini", "messages": [{"role": "user", "content": "Hello"}]}'
```

## Структура

```
llms_pet/
├── ZEN.md              # Практики и рекомендации
├── README.md
├── .env.example        # Шаблон переменных окружения
├── docker-compose.yml  # Bifrost AI Gateway + data volume
```

## Принципы

Основные принципы проекта описаны в [`ZEN.md`](ZEN.md). Кратко:

- Провайдер LLM — деталь реализации, код не должен от него зависеть
- Промпты — это код: версионируй, тестируй, храни отдельно
- Кешируй всё, логируй всё, считай стоимость каждого запроса
- Проект должен работать без внешних API-ключей (локальные модели для dev)
- Graceful degradation: сервис не падает с 500 из-за внешних зависимостей
