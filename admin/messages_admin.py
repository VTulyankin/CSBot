ADMIN_WELCOME_MESSAGE = """Добро пожаловать в панель администратора!

Вы можете управлять заявками пользователей:
- Просматривать и назначать заявки на себя
- Изменять статусы заявок
- Связываться с пользователями

Выберите действие в меню."""

ADMIN_MAIN_MENU = """Панель администратора

Выберите действие:"""

ADMIN_MY_TICKETS_HEADER = "Мои заявки:"
ADMIN_OPEN_TICKETS_HEADER = "Открытые заявки:"
ADMIN_CLOSED_TICKETS_HEADER = "Закрытые заявки:"
ADMIN_NO_TICKETS = "Нет заявок"

ADMIN_ASSIGN_CONFIRM = "Вы уверены, что хотите взять эту заявку в работу?"
ADMIN_ASSIGNED_SUCCESS = "Вы назначены на заявку #{ticket_id}"
ADMIN_UNASSIGNED_SUCCESS = "Вы сняты с заявки #{ticket_id}"
ADMIN_STATUS_CHANGED = "Статус заявки #{ticket_id} изменен"
ADMIN_NOT_ASSIGNED_ERROR = "Вы не назначены на эту заявку"
ADMIN_ALREADY_ASSIGNED_ERROR = "Вы уже назначены на эту заявку"
ADMIN_TAKE_TICKET_FIRST = "Сначала возьмите заявку на себя"
ADMIN_STATUS_CHANGE_IMPOSSIBLE = "Невозможно изменить статус"
ADMIN_ACTION_CANCELLED = "Действие отменено."

ADMIN_CONTACT_INFO = """Контактная информация:

ФИО: {full_name}
Подразделение: {department}
Контакт: {contact}
Username: {username}"""

BOT_SETUP_NOT_CONFIGURED = """Бот добавлен в группу, но еще не настроен!

ID группы: `{chat_id}`

Для завершения настройки:

1. Скопируйте ID группы выше (нажмите на него)
2. Откройте файл `tokens.py`
3. Найдите строку: `ADMIN_GROUP_ID = 0`
4. Замените на: `ADMIN_GROUP_ID = {chat_id}`
5. Сохраните файл и перезапустите бота

После перезапуска бот будет готов к работе в этой группе."""

BOT_SETUP_CONFIGURED = """Бот успешно настроен и готов к работе!

ID группы: `{chat_id}`

Последний запуск: {last_restart}
Последняя проверка: {last_check}

Новые заявки будут поступать в этот чат."""

BOT_CHECK_SUCCESS = "Проверка выполнена успешно!"

ADMIN_CHANGE_DESCRIPTION = "Пользователь изменил описание заявки #{ticket_id}"
ADMIN_CHANGE_PHOTO = "Пользователь изменил фото в заявке #{ticket_id}"
ADMIN_ADD_PHOTO = "Пользователь добавил фото к заявке #{ticket_id}"
ADMIN_CHANGE_ADDITIONAL = "Пользователь изменил {data_name} в заявке #{ticket_id}"
ADMIN_STATUS_CLOSED_BY_USER = "Пользователь закрыл заявку #{ticket_id}"
ADMIN_STATUS_REOPENED_BY_USER = "Пользователь открыл заявку #{ticket_id} повторно"
ADMIN_STATUS_CONFIRMED_BY_USER = "Пользователь подтвердил решение заявки #{ticket_id}"
ADMIN_STATUS_REJECTED_BY_USER = "Пользователь отклонил решение заявки #{ticket_id}"
ADMIN_STATUS_CHANGED_BY_ADMIN = "Администратор {admin_name} изменил статус заявки #{ticket_id} на: {status}"
ADMIN_CHANGE_IN_TICKET = "Изменения в заявке #{ticket_id}"


async def get_admin_ticket_info_text(ticket, context, admin_id):
    from ticket_status import get_status_emoji, get_status_text, get_admin_name

    status_emoji = get_status_emoji(ticket['status'])
    status_text = get_status_text(ticket['status'])
    assigned_admins = ticket.get('assigned_admins', [])
    is_assigned = admin_id in assigned_admins

    text = f"""Заявка #{ticket['id']}

Категория обращения: {ticket['category']}
Тип обращения: {ticket['issue_type']}
Тип проблемы: {ticket['problem']}
Описание: {ticket['description']}"""

    if ticket.get('additional_data_name') and ticket.get('additional_data_value'):
        text += f"\n{ticket['additional_data_name']}: {ticket['additional_data_value']}"

    text += f"""

Создана: {ticket['created_at']}
Статус: {status_emoji} {status_text}

"""

    if is_assigned:
        text += f"\nПользователь: {ticket['full_name']}"

    if assigned_admins and len(assigned_admins) > 0:
        admin_names = []
        for aid in assigned_admins:
            admin_name = await get_admin_name(aid, context)
            admin_names.append(admin_name)
        text += f"\nНазначены: {', '.join(admin_names)}\n"

    text += "\nВыберите действие:"
    return text


def get_group_ticket_notification(ticket, assigned_admin_name=None):
    text = f"""Новая заявка #{ticket['id']}

Категория обращения: {ticket['category']}
Тип обращения: {ticket['issue_type']}
Тип проблемы: {ticket['problem']}
Описание: {ticket['description']}"""

    if ticket.get('additional_data_name') and ticket.get('additional_data_value'):
        text += f"\n{ticket['additional_data_name']}: {ticket['additional_data_value']}"

    if assigned_admin_name:
        text += f"\n\nНазначен: {assigned_admin_name}"

    return text
