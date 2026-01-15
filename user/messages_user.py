WELCOME_MESSAGE = """Добро пожаловать в систему поддержки!

Здесь вы можете:
- Создать заявку на решение проблемы
- Отслеживать статус ваших заявок
- Получать уведомления о ходе решения"""

MAIN_MENU_MESSAGE = """Главное меню

Выберите действие:
"""

SELECT_CATEGORY_MESSAGE = "Выберите категорию обращения:"

SELECT_ISSUE_TYPE_MESSAGE = "Категория обращения: {category}\n\nВыберите тип обращения:"

SELECT_PROBLEM_MESSAGE = "Тип обращения: {issue_type}\n\nВыберите тип проблемы:"

DESCRIBE_PROBLEM_MESSAGE = """Опишите проблему более подробно:

- Что именно произошло?
- Когда проблема возникла?
- Какие действия уже предприняты?
"""

SEND_PHOTO_MESSAGE = "Пришлите фото/скриншот проблемы (если есть):"

CHECK_USER_DATA_MESSAGE = "Проверьте ваши личные данные:\n\nФИО: {}\nПодразделение: {}\nКонтакт: {}\n\nНажмите на кнопку, чтобы изменить соответствующее поле, или подтвердите данные:"

CHECK_TICKET_DATA_MESSAGE = "Проверьте информацию по заявке"

INPUT_FULL_NAME_MESSAGE = "Введите ваше ФИО (минимум два слова):"

INPUT_DEPARTMENT_MESSAGE = "Введите ваше подразделение/отдел:"

INPUT_CONTACT_MESSAGE = "Введите ваши контактные данные (телефон в формате +7XXXXXXXXXX, 8XXXXXXXXXX или email):"

INPUT_NEW_DESCRIPTION_MESSAGE = "Введите новое описание проблемы:"

INPUT_NEW_PHOTO_MESSAGE = "Пришлите новое фото:"

INPUT_NEW_ADDITIONAL_DATA_MESSAGE = "Введите новое значение для {data_name}:"

ERROR_INVALID_FULL_NAME = "ФИО должно содержать минимум два слова и только буквы.\n\nВведите ФИО:"

ERROR_INVALID_CONTACT = "Неверный формат контакта.\n\nВведите новый контакт (телефон в формате +7XXXXXXXXXX, 8XXXXXXXXXX или email):"

SUCCESS_TICKET_CREATED = "Заявка #{ticket_id} успешно создана!\n\nВы можете отслеживать её статус в разделе 'Мои заявки'."

ERROR_TICKET_CREATION = "Ошибка при создании заявки. Попробуйте снова."

ERROR_TICKET_NOT_FOUND = "Заявка не найдена"

SUCCESS_TICKET_CLOSED = "Заявка #{ticket_id} успешно закрыта."

TICKET_REOPENED = "Заявка #{ticket_id} открыта повторно."

NO_OPEN_TICKETS = "У вас нет заявок."

MY_TICKETS_HEADER = "Все ваши заявки:\nВыберите заявку для просмотра:"

PROBLEM_SOLVED_MESSAGE = "Рады, что смогли помочь!"

TICKET_RESOLVED_CONFIRMATION = "Подтвердите, что проблема действительно решена:"

TICKET_CONFIRMED_BY_USER = "Спасибо! Заявка #{ticket_id} закрыта."

TICKET_REOPENED_BY_USER = "Заявка #{ticket_id} возвращена на рассмотрение. Администратор продолжит работу."


def get_ticket_info_text(ticket):
    from ticket_status import get_status_emoji, get_status_text

    status_emoji = get_status_emoji(ticket['status'])
    status_text = get_status_text(ticket['status'])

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

Выберите действие:
"""

    return text


def get_ticket_preview_text(ticket_data):
    text = f"""{CHECK_TICKET_DATA_MESSAGE}

Тип проблемы: {ticket_data.get('problem', 'Не указана')}
Описание: {ticket_data.get('description', 'Не указано')}"""

    if ticket_data.get('additional_data_name') and ticket_data.get('additional_data_value'):
        text += f"\n{ticket_data['additional_data_name']}: {ticket_data['additional_data_value']}"

    if ticket_data.get('photo'):
        text += "\n\nФото прикреплено"

    text += "\n\nНажмите на кнопку, чтобы изменить соответствующее поле, или подтвердите создание заявки:"

    return text
