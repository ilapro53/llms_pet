# LLM Pet Project

Тестовая сборка-шаблон для экспериментов с LLM-сервисами.

## Быстрый старт (с 0)

### 1. Сгенерировать ключи Infisical

```bash
python3 scripts/setup-infisical.py --create
# или интерактивно:
python3 scripts/setup-infisical.py
```

Будут созданы `secrets/infisical.env` и настроен `ENCRYPTION_KEY`.

### 2. Запустить Infisical

```bash
docker compose -f docker-compose.infisical.yml up -d
# открыть http://localhost:8081/admin/signup
```

### 3. Настроить Infisical (UI)

**Создать проект:** `Home > Secrets Management > Projects > Add New Project`

Добавить секреты (окружение Development):

| Key | Value |
|-----|-------|
| `AIPROVIDER__OPENCODE_GO_API_BASE` | `https://opencode.ai/zen/go/v1/` |
| `AIPROVIDER__OPENCODE_GO_API_KEY` | `sk-...` |
| `AIPROVIDER__OPENCODE_GO_ADAPTER` | `openai` |
| `AIPROVIDER__OPENCODE_GO_MODELS` | `deepseek-v4-flash,minimax-m3,qwen3.7-max` |

### 4. Создать Machine Identity

`Organization > Access Control > Machine Identities` → **Create Identity**.

В Identity → **Authentication** → **Add Auth Method** → **Universal Auth**.
Скопировать **client-id** и **client-secret**.

Там же → **Projects** → **Add to Project** → AI Keys → роль **Member**.

Скопировать **Project ID**: `... > Administration > Settings > General > Copy Project ID`.

Заполнить `secrets/aisix.env` (по образу `secrets/aisix.env.example`):

```ini
INFISICAL_CLIENT_ID=<client-id>
INFISICAL_CLIENT_SECRET=<client-secret>
INFISICAL_PROJECT_ID=<project-id>
INFISICAL_API_URL=http://infisical-backend:8080/api
INFISICAL_ENV=dev
```

### 5. Запустить кластер

```bash
docker compose up -d
```

При старте AISIX сам выполнит `sync-providers.py` — подтянет `AIPROVIDER__*` секреты из Infisical и создаст провайдеров.

### 6. Проверить

```bash
curl http://localhost:4000/v1/chat/completions \
  -H "Authorization: Bearer test-key" \
  -H "Content-Type: application/json" \
  -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"hi"}]}'
```

## Сервисы

| Сервис | Описание | Порты |
|--------|----------|-------|
| **AISIX** | AI Gateway (Rust), etcd-backed | `:3001` admin, `:4000` LB |
| **Bifrost** | AI Gateway (Go), Web UI | `:8080` |
| **nginx** | Балансировщик AISIX (primary/backup) | `:4000` |
| **etcd** | Хранилище конфигов AISIX | `:2379` |
| **Infisical** | Self-hosted secrets manager | `:8081` |

### AISIX

Два инстанса: `aisix` (primary) и `aisix-2` (backup):
```
:4000 → nginx → aisix → etcd → upstream LLM
              └→ aisix-2 (backup)
```

При старте entrypoint запускает `sync-providers.py`, который:
1. Получает токен Machine Identity из `secrets/aisix.env`
2. Запрашивает `AIPROVIDER__*` секреты у Infisical
3. Создаёт/обновляет провайдеров и модели через AISIX Admin API

### Infisical

Self-hosted secrets management (`:8081`). PostgreSQL с AES-256 на уровне приложения.
Данные PG хранятся в `./data/infisical-db/pg/` (bind mount).

## Структура

```
llms_pet/
├── ZEN.md
├── README.md
├── docker-compose.yml
├── docker-compose.infisical.yml
├── configs/            # конфиги (в git)
│   ├── aisix.yaml
│   ├── infisical.conf.env
│   └── nginx-lb.conf
├── secrets/            # секреты (gitignored)
│   ├── aisix.env
│   ├── aisix.env.example
│   ├── infisical.env
│   └── infisical.env.example
├── scripts/
│   ├── sync-providers.py
│   └── setup-infisical.py
├── services/
│   └── aisix/          # кастомный образ AISIX с Python + Infisical CLI
├── data/               # bind mount volumes (gitignored)
│   ├── etcd/data/
│   ├── infisical-db/pg/
│   └── bifrost/
├── obsidian/           # база знаний
│   ├── vault-user/
│   └── vault-internal/
├── project-skills/     # opencode skills
└── .gitignore
```

## Бекап и восстановление

### Что бекапить

| Данные | Где | Критичность |
|--------|-----|-------------|
| `secrets/infisical.env` | файл (gitignored) | ⚠️ без `ENCRYPTION_KEY` БД не расшифровать |
| `secrets/aisix.env` | файл (gitignored) | 🔄 легко восстановить через UI |
| `data/infisical-db/pg/` | bind mount | 💾 все AIPROVIDER секреты |
| `data/etcd/data/` | bind mount | 🔄 восстанавливается `sync-providers.py` |
| `data/bifrost/` | bind mount | 🔄 настройки Bifrost |

### Полный бэкап

```bash
# Остановить всё
docker compose down
docker compose -f docker-compose.infisical.yml down

# Скопировать данные
$backup = "backup-$(Get-Date -Format 'yyyy-MM-dd')"
New-Item -ItemType Directory -Path $backup
Copy-Item "secrets" -Destination "$backup/secrets" -Recurse
Copy-Item "data/infisical-db/pg" -Destination "$backup/pg" -Recurse
Copy-Item "data/etcd/data" -Destination "$backup/etcd" -Recurse
```

### Полное восстановление

```bash
# Остановить всё
docker compose down -v 2>$null
docker compose -f docker-compose.infisical.yml down -v 2>$null

# Восстановить секреты и данные
Copy-Item "$backup/secrets" -Destination "." -Recurse
Copy-Item "$backup/pg" -Destination "data/infisical-db/pg" -Recurse
Copy-Item "$backup/etcd" -Destination "data/etcd/data" -Recurse

# Перезапустить всё
docker compose -f docker-compose.infisical.yml up -d
docker compose up -d
```

### Восстановление после полной потери (нет бэкапа)

```bash
# 1. Заново сгенерировать ключи Infisical
python3 scripts/setup-infisical.py --create

# 2. Поднять Infisical
docker compose -f docker-compose.infisical.yml up -d

# 3. Открыть http://localhost:8081, зарегистрировать админа,
#    создать проект AI Keys, добавить AIPROVIDER__* секреты,
#    создать Machine Identity, заполнить secrets/aisix.env

# 4. Поднять кластер
docker compose up -d
```

## Принципы

Основные принципы проекта описаны в [`ZEN.md`](ZEN.md). Кратко:

- Провайдер LLM — деталь реализации, код не должен от него зависеть
- Промпты — это код: версионируй, тестируй, храни отдельно
- Кешируй всё, логируй всё, считай стоимость каждого запроса
- Грациозная деградация: сервис не падает с 500 из-за внешних зависимостей
