# LLM Pet Project

Тестовая сборка-шаблон для экспериментов с LLM-сервисами.

## Принципы разработки

Основные принципы проекта описаны в [`ZEN.md`](ZEN.md).

## Быстрый старт (с 0)

### 1. Сгенерировать ключи Infisical

```bash
python3 scripts/setup-infisical.py --create
```

### 2. Запустить Infisical

```bash
docker compose -f docker-compose.infisical.yml up -d
# открыть http://localhost:8081/admin/signup
```

### 3. Настроить Infisical (UI)

**Создать проект:** `Home > Secrets Management > Projects > Add New Project`

**Создать папки в проекте** → **Secrets**:
- `/aisix_ai_providers` — для AIPROVIDER конфигов провайдеров
- `/aisix_keys` — для API ключей доступа к AISIX

**Добавить секреты в `/aisix_ai_providers`** (окружение Development):

| Key | Value |
|-----|-------|
| `AIPROVIDER__OPENCODE_GO_API_BASE` | `https://opencode.ai/zen/go/v1/` |
| `AIPROVIDER__OPENCODE_GO_API_KEY` | `sk-...` |
| `AIPROVIDER__OPENCODE_GO_ADAPTER` | `openai` |
| `AIPROVIDER__OPENCODE_GO_MODELS` | `deepseek-v4-flash,minimax-m3` |

**Добавить ключи в `/aisix_keys`**:

| Key | Value |
|-----|-------|
| `test-key` | `test-key` |

### 4. Создать Machine Identity

`Organization > Access Control > Machine Identities` → **Create Identity**.

В Identity → **Authentication** → **Add Auth Method** → **Universal Auth**.
Скопировать **client-id** и **client-secret**.

Там же → **Projects** → **Add to Project** → AI Keys → роль **Member**.

Скопировать **Project ID**: `... > Administration > Settings > General > Copy Project ID`.

Заполнить `secrets/aisix.env` (по образу `secrets/aisix.env.example`).

### 5. Настроить вебхуки

`... > Administration > Settings > Webhooks` → **Add Webhook** (дважды):

| URL | Secret Path | Среда |
|-----|-------------|-------|
| `http://aisix.local:8082/webhook/update` | `/aisix_ai_providers` | dev |
| `http://aisix.local:8082/webhook/update` | `/aisix_keys` | dev |

### 6. Запустить кластер

```bash
docker compose up -d
```

При старте AISIX сам выполнит синхронизацию. При изменении секретов в Infisical — вебхуки дёрнут синхронизацию мгновенно.

### 7. Проверить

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
| **nginx** | Балансировщик AISIX (primary/backup) | `:4000` |
| **etcd** | Хранилище конфигов AISIX | `:2379` |
| **Infisical** | Self-hosted secrets manager | `:8081` |

### AISIX

Два инстанса: `aisix` (primary) и `aisix-2` (backup):
```
:4000 → nginx → aisix → etcd → upstream LLM
              └→ aisix-2 (backup)
```

Синхронизация:
- **При старте:** entrypoint → `infisical run` → `sync-providers.py` → AISIX Admin API
- **При изменении:** Infisical webhook → `webhook-receiver.py` (:8082) → `sync-providers.py`
- **Оба пути** обрабатывают `/aisix_ai_providers` (провайдеры) и `/aisix_keys` (API ключи)

### Infisical

Self-hosted secrets management (`:8081`). PostgreSQL с AES-256 на уровне приложения.
Данные PG в `./data/infisical-db/pg/` (bind mount).

## Структура

```
llms_pet/
├── ZEN.md / README.md
├── docker-compose.yml / docker-compose.infisical.yml
├── configs/               # в git
│   ├── aisix.yaml
│   ├── infisical.conf.env
│   └── nginx-lb.conf
├── secrets/               # gitignored
│   ├── aisix.env / infisical.env
│   └── *.example
├── scripts/
│   ├── sync-providers.py          # синхронизация Infisical → AISIX
│   ├── webhook-receiver.py        # вебхук-сервер (:8082)
│   └── setup-infisical.py         # генерация ключей Infisical
├── services/
│   └── aisix/                     # кастомный образ (Python + Infisical CLI)
├── data/                          # bind mount volumes (gitignored)
│   ├── etcd/data/
│   └── infisical-db/pg/
├── obsidian/                      # база знаний
│   ├── vault-user/
│   ├── vault-internal/
│   └── vault-ai/                  # автонаполняемая для ИИ
└── project-skills/
```

## Бекап и восстановление

### Что бекапить

| Данные | Где | Критичность |
|--------|-----|-------------|
| `secrets/infisical.env` | файл | ⚠️ без `ENCRYPTION_KEY` БД не расшифровать |
| `data/infisical-db/pg/` | bind mount | 💾 все секреты |
| `secrets/aisix.env` | файл | 🔄 легко восстановить через UI |
| `data/etcd/data/` | bind mount | 🔄 восстанавливается `sync-providers.py` |

```bash
# Бекап
docker compose down && docker compose -f docker-compose.infisical.yml down
backup="backup-$(date +%F)"
mkdir -p "$backup" && cp -r secrets "$backup/secrets" && cp -r data/infisical-db/pg "$backup/pg"

# Восстановление
cp -r "$backup/secrets" . && cp -r "$backup/pg" data/infisical-db/pg
docker compose -f docker-compose.infisical.yml up -d && docker compose up -d
```

## Текущее состояние

### Что работает
- AISIX (2 инстанса + nginx LB primary/backup) — `:4000`
- etcd (bind mount) — конфиги AISIX
- Infisical (PG + Redis) — Web UI `:8081`
- Синхронизация при старте: entrypoint → `infisical run` → `sync-providers.py`
- Синхронизация при изменении: Infisical webhook → `webhook-receiver.py` (:8082) → `sync-providers.py`
- Адаптивный рассинхрон: `delay = f(api_keys / TOKENS_PER_CLUSTER)`
- Obsidian vaults (user, internal, ai) — база знаний

### TODO / идеи
Подробнее в [`TODO.md`](TODO.md):
- `TOKENS_PER_CLUSTER` — авторасчёт через аналитику
- Кэширование Infisical ответов в Redis
- AISIX admin key вынести в Infisical
- Каскадные вебхуки (1 запись в etcd → N инстансов через watch)
