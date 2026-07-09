# Secrets Flow

## Boot Sequence

```
1. secrets/infisical.env (on host) → Infisical bootstrap (ENCRYPTION_KEY, AUTH_SECRET, PG creds)
2. Infisical starts → user registers admin → creates project "AI Keys"
3. User adds AIPROVIDER__* secrets to Infisical via UI
4. Machine Identity created → credentials saved to secrets/aisix.env
5. AISIX starts → entrypoint runs sync-providers.py → Infisical API → AIPROVIDER vars → AISIX Admin API
```

## File Separation

| File | Git | Contains |
|------|-----|----------|
| `secrets/infisical.env` | ignored | ENCRYPTION_KEY, AUTH_SECRET, POSTGRES_USER/PASS, DB_CONNECTION_URI |
| `secrets/aisix.env` | ignored | INFISICAL_CLIENT_ID, INFISICAL_CLIENT_SECRET, INFISICAL_PROJECT_ID |
| `configs/infisical.conf.env` | in git | NODE_ENV, SITE_URL, POSTGRES_HOST/PORT/DB, REDIS_URL |

## История: путаница с env-файлами (ref: session-ses_0be8.md)

В сессии была путаница: Machine Identity credentials изначально поместили в 
`configs/infisical.secrets.env`. Пользователь заметил, что их читает AISIX, 
а не Infisical. Попытка исправить docker-compose.yml в сессии упала с ошибкой,
но следующие коммиты исправили:

| Коммит | Что изменилось |
|--------|---------------|
| `75f47e1` | Оба инстанса → `configs/aisix.secrets.env` |
| `a5a577a` | Оба инстанса → `secrets/aisix.env` |

В текущем HEAD (`2b1ec9b`) оба инстанса используют `secrets/aisix.env` — консистентно.

Итоговое разделение:
- `secrets/infisical.env` — только для Infisical сервера: ENCRYPTION_KEY, AUTH_SECRET, PG credentials
- `secrets/aisix.env` — только для AISIX: INFISICAL_CLIENT_ID, INFISICAL_CLIENT_SECRET, INFISICAL_PROJECT_ID

### Как это выяснялось (итеративный процесс из сессии)

1. Ассистент предложил класть Machine Identity credentials в `infisical.secrets.env`
2. Пользователь заметил несоответствие: их читает AISIX, а не Infisical
3. Ассистент создал `configs/aisix.secrets.env` — но edit docker-compose.yml упал с ошибкой
4. В результате `aisix` и `aisix-2` временно читали разные env-файлы (осталось после неудачного edit)
5. Коммит `75f47e1` привёл оба инстанса к `configs/aisix.secrets.env`
6. Коммит `a5a577a` перенёс всё в `secrets/aisix.env` — финальная консистентная версия

Пользователь самостоятельно заполнял secrets и разбирался с UI, поправляя неточности ассистента в путях (Organization vs Project, роль Member vs Admin).

## ⚠️ Security: Machine Identity credentials в git history

Отладочный скрипт `scripts/check-infisical-connect.py` (создан в `a3e62c1`,
удалён в `9e7881a`) содержал **хардкодженные clientId и clientSecret** 
Machine Identity. Скрипт был в git с `a3e62c1` по `9e7881a` (1 коммит).
Credentials всё ещё доступны через:

```
git show a3e62c1:scripts/check-infisical-connect.py
```

Рекомендация: отозвать Machine Identity в Infisical и создать новую, 
т.к. credentials скомпрометированы через git history.

## AIPROVIDER Naming Convention
```
AIPROVIDER__<NAME>_API_BASE    = https://...
AIPROVIDER__<NAME>_API_KEY     = sk-...
AIPROVIDER__<NAME>_ADAPTER     = openai | anthropic | bedrock | ...
AIPROVIDER__<NAME>_MODELS      = model1,model2,model3
```
Provider name (`<NAME>`) can contain underscores (e.g. `OPENCODE_GO`).

## Recovery
- Without `secrets/infisical.env` → Infisical won't decrypt its DB
- Without `secrets/aisix.env` → AISIX can't fetch secrets → providers must be created manually
- Without both → full re-setup via `python3 scripts/setup-infisical.py --create`
