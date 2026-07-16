# TODO

## Стабилизация вебхуков

- [x] Вебхуки работают, Infisical шлёт `secrets.modified`
- [x] Infisical группирует изменения (4 ключа = 1 вебхук)
- [x] Каскадные вебхуки (syncer → AISIX Admin API → etcd → AISIX watch)
- [x] Отдельный syncer контейнер (один на все AISIX инстансы)
- [ ] Случайный рассинхрон обработки вебхуков (SYNC_MAX_DELAY)
- [ ] Кэширование Infisical ответов через Redis

## Масштабирование (идеи)

### Случайный рассинхрон
При массовом обновлении (10М ключей, 500 кластеров) каждый кластер получает вебхук.
Чтобы не DDOSить Infisical, syncer обрабатывает запрос со случайной
задержкой. Диапазон задержки должен расти с увеличением числа кластеров и ключей.

Формула: `random(0, SYNC_MAX_DELAY)` где `SYNC_MAX_DELAY` настраивается через env.

### Кэширование Infisical
Infisical использует Redis, но не кэширует ответы `/v4/secrets`. Каждый sync
делает N запросов к PostgreSQL. Решение: кэшировать ответы Infisical в Redis
(у нас есть infisical-redis) с коротким TTL (5-10с).

### Каскадные вебхуки
Текущая архитектура: Infisical → syncer → sync-providers.py → AISIX Admin API → etcd → AISIX watch.

Возможные улучшения:
- **Batch webhook processing:** группировать несколько вебхуков в один sync для снижения нагрузки на Infisical API
- **Selective sync:** синхронизировать только изменённые ресурсы (по `secretKey`), а не все подряд
- **Webhook retry с exponential backoff:** если sync не удался, повторять с увеличивающейся задержкой
- **Health check webhook endpoint:** добавить `/health` для мониторинга syncer
