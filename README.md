# LLM Pet Project

Тестовая сборка-шаблон для экспериментов с LLM-сервисами.

Репозиторий — заготовка, из которой можно быстро поднять нужный AI-сервис в Docker,
удалив лишнее. PostgreSQL, Qdrant, Redis, RabbitMQ, FastAPI, Celery — всё уже
описано в `docker-compose.yml`, бери и запускай.

## Быстрый старт

```bash
# 1. Клонировать
git clone <url>
cd llms_pet

# 2. Скопировать окружение
cp .env.example .env   # добавить API-ключи

# 3. Поднять инфраструктуру
docker compose up -d postgres redis qdrant rabbitmq

# 4. Запустить сервис (пример)
cd services/api && pip install -r requirements.txt && uvicorn app.main:app --reload
```

## Структура

```
llms_pet/
├── ZEN.md           # Практики и рекомендации
├── README.md
├── .env.example     # Шаблон переменных окружения
├── docker-compose.yml  # Инфраструктура (БД, очереди, векторные БД)
└── services/
    ├── api/         # REST API (FastAPI / Flask / etc.)
    ├── worker/      # Фоновые задачи (Celery / ARQ / etc.)
    ├── web/         # UI (Streamlit / React / Gradio / etc.)
    └── shared/      # Общие модули (adapters, config, utils)
```

## Принципы

Основные принципы проекта описаны в [`ZEN.md`](ZEN.md). Кратко:

- Провайдер LLM — деталь реализации, код не должен от него зависеть
- Промпты — это код: версионируй, тестируй, храни отдельно
- Кешируй всё, логируй всё, считай стоимость каждого запроса
- Проект должен работать без внешних API-ключей (локальные модели для dev)
- Graceful degradation: сервис не падает с 500 из-за внешних зависимостей
