# LLM Pet Project

Тестовая сборка-шаблон для экспериментов с LLM-сервисами.

## Принципы разработки

Основные принципы проекта описаны в [`ZEN.md`](ZEN.md).

## Бэкап Infisical

Скрипт `scripts/backup-infisical.py` создаёт 7z архив с секретами и данными БД:

```bash
# Создать бэкап в backups/
python3 scripts/backup-infisical.py

# Указать другую директорию
python3 scripts/backup-infisical.py --output my-backups/

# Удалить исходные файлы после бэкапа
docker compose -f docker-compose.infisical.yml down
python3 scripts/backup-infisical.py --reset
```

Архивируются:
- `secrets/aisix.env`
- `secrets/infisical.env`
- `data/infisical-db/`

## Быстрый старт (с 0)

### 1. Сгенерировать ключи Infisical

```bash
python3 scripts/setup-infisical.py
```

### 2. Запустить Infisical

```bash
docker compose -f docker-compose.infisical.yml up -d
# открыть http://localhost:8081/admin/signup
```

### 3. Создать Machine Identity

`Organization > Access Control > Machine Identities > Create Organization Machine Identity`** (role: **admin**, name example: **bootstrapper**).

В Identity: `Authentication > Auth Method > Universal Auth > Add Client Secret`. (name example: **bootstrap**).
Скопировать **Client ID** и **Client Secret**.

### 4. Запустить bootstrap

```bash
python3 scripts/bootstrap-infisical.py \
  --client-id <id> \
  --client-secret <secret> \
  --environment dev \
  --webhook-schema-path configs/infisical_webhook_examples/local.yaml
```

Скрипт создаст:
- Проект `main_project` (или `--project-name`)
- Папки `/aisix_ai_providers`, `/aisix_keys`
- Вебхуки по схеме (адреса × пути к секретам)
- `secrets/aisix.env` с credentials

Присоединиться к проекту:
`Organization > Secrets Management > All Projects > Join as Admin`

### 5. Создать Machine Identity для AISIX

В Infisical UI создайте Machine Identity для AISIX:

1. Перейдите в `Organization > Secrets Management > <проект> > Access Control > Machine Identities > Add Machine Identity to Project`
2. Укажите имя (например, `aisix-secret-1`), роль **member**
3. В Identity: `Authentication > Auth Method > Universal Auth > Add Client Secret`. (name example: **aisix-1**).
4. Скопируйте **Client ID** и **Client Secret**
5. Добавьте их в `secrets/aisix.env`:
    ```bash
    INFISICAL_CLIENT_ID=<client-id>
    INFISICAL_CLIENT_SECRET=<client-secret>
    ```
6. Скопируйте `secrets/aisix.env` на все кластеры где будет запускаться AISIX
7. Перезапустите кластеры
    ```bash
    docker compose up -d
    ```

### 6. Добавить секреты в Infisical

**В `/aisix_ai_providers`** (окружение Development):

| Key | Value |
|-----|-------|
| `AIPROVIDER__<provider_name>_API_BASE` | `https://<url>/v1/` |
| `AIPROVIDER__<provider_name>_API_KEY` | `...` |
| `AIPROVIDER__<provider_name>_ADAPTER` | `openai` / `anthropic` / [...](https://github.com/api7/aisix#-supported-providers) |
| `AIPROVIDER__<provider_name>_MODELS` | `<model-1>,<model-2>,...` |

**В `/aisix_keys`**:

| Key | Value |
|-----|-------|
| `test-key` | `test-key` |

### 7. Запустить кластер

```bash
docker compose up -d
```

При старте AISIX подключается к etcd. При изменении секретов в Infisical — syncer получает вебхук и синхронизирует изменения через AISIX Admin API в etcd, откуда все AISIX инстансы подхватывают автоматически.

### 8. Проверить

```bash
curl http://localhost:4000/v1/chat/completions \
  -H "Authorization: Bearer test-key" \
  -H "Content-Type: application/json" \
  -d '{"model":"deepseek-v4-flash","messages":[{"role":"user","content":"hi"}]}'
```

## Webhook Schema

Файл `configs/infisical_webhook_examples/local.yaml` описывает конфигурацию вебхуков для `bootstrap-infisical.py`:

```yaml
protocol: http
port: 8082

addresses:
  - host: syncer

path: /webhook/update
secret_key: my-secret-key

secret_paths:
  - /aisix_ai_providers
  - /aisix_keys

events:
  - secrets.modified
```

**Параметры:**
- `protocol` — глобальный протокол (http/https)
- `port` — глобальный порт (опционально)
- `addresses` — список адресов (host обязателен, protocol опционально)
- `path` — путь URL без адреса
- `secret_key` — ключ для подписи вебхуков
- `secret_paths` — пути к секретам в Infisical
- `events` — триггеры: `secrets.modified`, `secrets.rotation-failed`, `honey-token.triggered`

Количество вебхуков = `len(addresses) × len(secret_paths)`.

## Сервисы

| Сервис | Описание | Порты |
|--------|----------|-------|
| **AISIX** | AI Gateway (Rust), etcd-backed | `:3001` admin, `:4000` LB |
| **nginx** | Балансировщик AISIX (primary/backup) | `:4000` |
| **etcd** | Хранилище конфигов AISIX | `:2379` |
| **syncer** | Webhook receiver + sync to AISIX | `:8082` |
| **Infisical** | Self-hosted secrets manager | `:8081` |

### AISIX

Два инстанса: `aisix` (primary) и `aisix-2` (backup):
```
:4000 → nginx → aisix → etcd → upstream LLM
              └→ aisix-2 (backup)
```

AISIX читает конфигурацию из etcd и автоматически подхватывает изменения через watch.

### Syncer

Отдельный контейнер для webhook receiver и синхронизации:
```
Infisical webhook → syncer:8082 → sync-providers.py → AISIX Admin API → etcd
```

- **При изменении:** Infisical webhook → `syncer` → `sync-providers.py` → AISIX Admin API → etcd
- **Cleanup mode:** удаляет из AISIX ресурсы, которых нет в Infisical
- Обрабатывает `/aisix_ai_providers` (провайдеры) и `/aisix_keys` (API ключи)

### Infisical

Self-hosted secrets management (`:8081`). PostgreSQL с AES-256 на уровне приложения.
Данные PG в `./data/infisical-db/pg/` (bind mount).

## Структура

```
llms_pet/
├── ZEN.md / README.md / TODO.md
├── pyproject.toml / requirements.txt
├── docker-compose.yml / docker-compose.infisical.yml
├── configs/               # в git
│   ├── aisix.yaml
│   ├── infisical.conf.env
│   ├── nginx-lb.conf
│   └── infisical_webhook_examples/
│       └── local.yaml     # схема вебхуков для bootstrap
├── secrets/               # gitignored
│   ├── aisix.env / infisical.env
│   └── *.example
├── scripts/
│   ├── bootstrap-infisical.py     # настройка проекта через Machine Identity
│   ├── sync-providers.py          # синхронизация Infisical → AISIX (с cleanup)
│   ├── webhook-receiver.py        # вебхук-сервер (:8082), запускается в syncer
│   ├── setup-infisical.py         # генерация ключей Infisical
│   └── backup-infisical.py        # бэкап secrets/ и data/infisical-db/
├── services/
│   ├── aisix/                     # кастомный образ (Python + Infisical CLI)
│   └── syncer/                    # webhook receiver + sync (Python + Infisical CLI)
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
- Syncer — отдельный контейнер для webhook receiver и синхронизации (`:8082`)
- Синхронизация при изменении: Infisical webhook → `syncer` → `sync-providers.py` → AISIX Admin API → etcd
- AISIX автоматически подхватывает изменения из etcd через watch
- Cleanup mode: syncer удаляет из AISIX ресурсы, которых нет в Infisical
- Адаптивный рассинхрон: `delay = f(api_keys / TOKENS_PER_CLUSTER)`
- Obsidian vaults (user, internal, ai) — база знаний

### TODO / идеи
Подробнее в [`TODO.md`](TODO.md):
- `TOKENS_PER_CLUSTER` — авторасчёт через аналитику
- Кэширование Infisical ответов в Redis
- AISIX admin key вынести в Infisical
