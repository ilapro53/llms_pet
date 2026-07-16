# LLM Pet Project — AI Knowledge Base

Автонаполняемая база знаний для ИИ-агентов.

## Архитектура
- [[architecture/overview]] — общая схема и зависимости
- [[architecture/secrets-flow]] — как секреты попадают из Infisical в AISIX

## Сервисы
- [[services/aisix]] — AI Gateway (Rust), etcd-backed
- [[services/syncer]] — webhook receiver + sync (Python + Infisical CLI)
- [[services/infisical]] — secrets manager (self-hosted)
- [[services/etcd]] — key-value store for AISIX config

## Инфраструктура
- [[infrastructure/docker-compose]] — оба compose-файла, команды
- [[infrastructure/scripts]] — setup-infisical.py, sync-providers.py, entrypoint
- [[infrastructure/proxies]] — nginx LB

## Операции
- [[operations/backup]] — бекап и восстановление
- [[operations/troubleshooting]] — частые проблемы и решения

## Связанные vaults
- `../vault-internal/Infisical/ui/` — навигация по Infisical UI (пути, Access Control, Machine Identity)
- `../vault-internal/Infisical/ui/access-control.md` — создание Machine Identity (Organization > Access Control)
- `../vault-internal/Infisical/ui/project-settings.md` — где найти Project ID

## История разработки
- `session-ses_0be8.md` — сессия создания vault и настройки Infisical. Содержит исправления
  путей UI (Organization vs Project, роль Member vs Admin) и рефакторинг env-файлов.

