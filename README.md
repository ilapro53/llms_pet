# LLM Pet Project

Тестовая сборка-шаблон для экспериментов с LLM-сервисами.

## Сервисы

| Сервис | Описание | Порты |
|--------|----------|-------|
| **AISIX** (api7) | AI Gateway, etcd-backed | `:3001` admin, `:4000` LB |
| **Bifrost** (maximhq) | AI Gateway, Web UI | `:8080` |
| **nginx** | Балансировщик для AISIX | `:4000` |
| **etcd** (gocryptfs) | Хранилище конфигов AISIX | `:2379` |
| **Infisical** | Self-hosted secrets manager | `:8081` |

## AISIX

Два инстанса: `aisix` (primary) и `aisix-2` (backup). nginx на `:4000` распределяет
запросы — пока primary жив, backup не используется.

```
:4000 → nginx → aisix → etcd → upstream LLM
              └→ aisix-2 (backup)
```

```bash
docker compose up -d aisix aisix-2 etcd lb
```

### Добавление провайдеров через AIPROVIDER

Создать провайдера и модели в AISIX можно через переменные окружения:

```bash
set AIPROVIDER__OPENCODE_GO_API_BASE=https://opencode.ai/zen/go/v1/
set AIPROVIDER__OPENCODE_GO_API_KEY=sk-...
set AIPROVIDER__OPENCODE_GO_ADAPTER=openai
set AIPROVIDER__OPENCODE_GO_MODELS=model1,model2,model3

python3 scripts/sync-providers.py
```

Скрипт читает `AIPROVIDER__<NAME>_*`, создаёт/обновляет провайдера в AISIX
через Admin API (`:3001`). Имя провайдера может содержать подчёркивания
(например `AIPROVIDER__OPENCODE_GO_...`).

Подробнее: [project-skills/aisix-admin/SKILL.md](project-skills/aisix-admin/SKILL.md)

## Infisical

Self-hosted secrets management. Web UI на `:8081`. Секреты хранятся в
PostgreSQL (шифрование AES-256), управляются через веб-дашборд.

В Infisical можно хранить `AIPROVIDER__*` переменные, а синхронизировать
через экспорт:

```bash
infisical run -- python3 scripts/sync-providers.py
# или
export $(infisical export --format=dotenv-export)
python3 scripts/sync-providers.py
```

## Структура

```
llms_pet/
├── ZEN.md
├── README.md
├── docker-compose.yml
├── docker-compose.infisical.yml
├── configs/
│   ├── aisix.yaml
│   └── nginx-lb.conf
├── scripts/
│   ├── sync-providers.py
│   └── setup-infisical.ps1
├── project-skills/
│   └── aisix-admin/SKILL.md
├── services/
│   └── etcd-secure/
└── .gitignore
```

## Принципы

Основные принципы проекта описаны в [`ZEN.md`](ZEN.md). Кратко:

- Провайдер LLM — деталь реализации, код не должен от него зависеть
- Промпты — это код: версионируй, тестируй, храни отдельно
- Кешируй всё, логируй всё, считай стоимость каждого запроса
- Грациозная деградация: сервис не падает с 500 из-за внешних зависимостей
