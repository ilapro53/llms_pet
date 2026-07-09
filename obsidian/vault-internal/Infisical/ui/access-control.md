# Access Control

## Organization Level
Путь: `Organization > Access Control > Machine Identities`

Создаётся на уровне организации, не проекта.

### Создание Machine Identity
1. **Create Identity** → дать имя
2. Перейти в Identity → **Authentication** → **Add Auth Method** → **Universal Auth**
3. Получить **client-id** и **client-secret**

### После создания
Добавить Identity в проект:
- В Identity → **Projects** → **Add to Project** → выбрать проект → роль **Member**

## Project Level
Путь: `<Проект> > Administration > Access Control`

Вкладки: **Users** (по умолчанию), **Machine Identities**, **Groups**, **Service Tokens**, **Roles**

### Machine Identities (в проекте)
Кнопки: **Permission Audit**, **Options** (Copy Machine Identity ID, Assume Privileges, Remove From Project)

Боксы:
- **Details:** Name, ID, Managed by, Metadata, Joined project
- **Authentication** (Configure authentication methods — управляется на уровне организации)
- **Project Roles** — Edit roles, список ролей
- **Project Additional Privileges**
