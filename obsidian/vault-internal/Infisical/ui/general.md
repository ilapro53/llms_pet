# Infisical UI — Навигация

Главного меню нет. В левом верхнем углу — выпадающий список организаций (по умолчанию уже выбрана).

## Боковая панель (основные разделы)

### General
- **Home** — главная страница (по умолчанию)
- **Integrations**

### Administration
- **Access Control**
- **Usage & Billing** — оплата подписки
- **Audit Logs** — платная функция
- **Settings**

---

## General > Home

Страница с 5 разделами, у каждого счётчики:

| Раздел | Описание | Счётчики |
|--------|----------|----------|
| **Secrets Management** | Централизованное хранение секретов | secrets, environments, projects |
| **Certificate Manager** | X.509 сертификаты (TLS, mTLS, code signing) | certificates, CAs, signers |
| **KMS** | Криптографические ключи | keys, clients, projects |
| **Secret Scanning** | Поиск утечек секретов | data sources, resources, projects |
| **Privileged Access Manager** | JIT-доступ с session brokering | accounts, account templates, folders |

---

## General > Home > Secrets Management

В хедере появляется второй элемент пути: **Secrets Management**.

Боковое меню:
- **Projects** (по умолчанию)
- **Secret Sharing**
- **Project Settings**

### Projects — список проектов

По умолчанию пусто. Кнопка **Add New Project** справа над списком.
Фильтры: **My Projects** (по умолчанию) / **All Projects**

#### Форма Add New Project
- **Project Name**
- **Project Description** — опционально
- **Advanced Settings:**
  - Project Template (по умолч.: default)
  - KMS (по умолч.: Default Infisical KMS)

### `<Проект>` — страница проекта

Боковая панель:
- **Secrets** (по умолчанию)
- **Approvals**
- **Integrations**
- **Insights** — платная функция
- **Administration:**
  - **Access Control**
  - **Audit Logs** — платная функция
  - **Settings**

#### Secrets — список секретов

Фильтр сред (чекбоксы): All Environments / Development / Staging / Production

#### Administration > Settings

Боковая панель:
- **General** (по умолчанию)
- **Environments**
- **Tags**
- **Policies**
- **Encryption**
- **Workflow Integrations**
- **Webhooks**

##### General — настройки проекта

- Project Overview:
  - Copy Project Slug
  - Copy Project ID
  - Project name (текстовое поле)
  - Project slug (текстовое поле)
  - Project description (текстовое поле)
- Audit Logs Retention (дней, 0 = без ограничения)
- Delete Protection (чекбокс)
- Danger Zone:
  - Delete `<Проект>`
  - Leave `<Проект>`

##### Environments — окружения

| Name | Slug | |
|------|------|---|
| Development | dev | ↓ / ⋮ |
| Staging | staging | ↑ / ↓ / ⋮ |
| Production | prod | ↑ / ⋮ |

- Кнопка **Create Environment**

#### Administration > Access Control

Вкладки:
- **Users** (по умолчанию)
- **Machine Identities**
- **Groups**
- **Service Tokens**
- **Roles**

##### Machine Identities

Кнопки: **Permission Audit**, **Options** (Copy Machine Identity ID, Assume Privileges, Remove From Project)

Боксы:
- **Details:** Name, ID, Managed by, Metadata, Joined project
- **Authentication** (Configure authentication methods)
- **Project Roles:** Edit roles, список ролей
- **Project Additional Privileges**
