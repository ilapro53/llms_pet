# LLM Pet Project — AI Knowledge Base

Автонаполняемая база знаний для ИИ-агентов.

## Архитектура
- [[architecture/overview]] — общая схема и зависимости
- [[architecture/secrets-flow]] — как секреты попадают из Infisical в AISIX

## Сервисы
- [[services/aisix]] — AI Gateway (Rust), etcd-backed
- [[services/infisical]] — secrets manager (self-hosted)
- [[services/bifrost]] — AI Gateway (Go), alternative
- [[services/etcd]] — key-value store for AISIX config

## Инфраструктура
- [[infrastructure/docker-compose]] — оба compose-файла, команды
- [[infrastructure/scripts]] — setup-infisical.py, sync-providers.py, entrypoint
- [[infrastructure/proxies]] — nginx LB, bifrost

## Операции
- [[operations/backup]] — бекап и восстановление
- [[operations/troubleshooting]] — частые проблемы и решения
