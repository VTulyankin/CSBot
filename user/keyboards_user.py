from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from ticket_status import get_status_emoji
from buttons_text import *
import math


def get_main_menu():
    keyboard = [
        [InlineKeyboardButton(BTN_CREATE_TICKET, callback_data="create_ticket")],
        [InlineKeyboardButton(BTN_MY_TICKETS, callback_data="my_tickets")]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_back_keyboard(after_ticket_created=False):
    button_text = BTN_TO_MAIN if after_ticket_created else BTN_BACK
    keyboard = [
        [InlineKeyboardButton(button_text, callback_data="back_to_main")]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_categories_keyboard():
    from config import TREE
    keyboard = []
    for idx, category in enumerate(TREE.keys()):
        keyboard.append([InlineKeyboardButton(category, callback_data=f"cat_{idx}")])
    keyboard.append([InlineKeyboardButton(BTN_BACK, callback_data="back_to_main")])
    return InlineKeyboardMarkup(keyboard)


def get_issue_types_keyboard(category):
    from config import TREE
    keyboard = []
    issue_types = list(TREE.get(category, {}).keys())
    for idx, issue_type in enumerate(issue_types):
        keyboard.append([InlineKeyboardButton(issue_type, callback_data=f"issue_{idx}")])
    keyboard.append([InlineKeyboardButton(BTN_BACK, callback_data="back_to_categories")])
    return InlineKeyboardMarkup(keyboard)


def get_problems_keyboard(category, issue_type):
    from config import TREE
    keyboard = []
    problems = list(TREE.get(category, {}).get(issue_type, {}).items())
    for idx, (problem_key, problem_name) in enumerate(problems):
        keyboard.append([InlineKeyboardButton(problem_name, callback_data=f"prob_{idx}")])
    keyboard.append([InlineKeyboardButton(BTN_BACK, callback_data="back_to_issue_types")])
    return InlineKeyboardMarkup(keyboard)


def get_instructions_keyboard():
    keyboard = [
        [InlineKeyboardButton(BTN_PROBLEM_SOLVED, callback_data="problem_solved")],
        [InlineKeyboardButton(BTN_CREATE_TICKET, callback_data="create_ticket_from_instructions")],
        [InlineKeyboardButton(BTN_BACK, callback_data="back_to_problems")]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_inline_tickets_keyboard(tickets, page=0, per_page=5):
    keyboard = []
    start = page * per_page
    end = start + per_page

    for ticket in tickets[start:end]:
        status_emoji = get_status_emoji(ticket['status'])
        keyboard.append([InlineKeyboardButton(
            f"{status_emoji} #{ticket['id']} - {ticket['problem'][:30]}...",
            callback_data=f"ticket_{ticket['id']}"
        )])

    total_pages = math.ceil(len(tickets) / per_page)
    if total_pages > 1:
        nav_buttons = []
        if page > 0:
            nav_buttons.append(InlineKeyboardButton(BTN_ARROW_BACK, callback_data=f"page_{page - 1}"))

        nav_buttons.append(InlineKeyboardButton(f"{page + 1}/{total_pages}", callback_data="page_indicator"))

        if end < len(tickets):
            nav_buttons.append(InlineKeyboardButton(BTN_ARROW_FORWARD, callback_data=f"page_{page + 1}"))

        keyboard.append(nav_buttons)

    keyboard.append([InlineKeyboardButton(BTN_BACK, callback_data="back_to_main")])
    return InlineKeyboardMarkup(keyboard)


def get_edit_ticket_keyboard(ticket):
    from ticket_status import TicketStatus
    from config import FIELDS_CONFIG, TREE

    keyboard = []
    status = ticket['status']

    problem_key = None
    for cat_name, cat_data in TREE.items():
        for issue_name, issue_data in cat_data.items():
            for prob_key, prob_name in issue_data.items():
                if prob_name == ticket['problem']:
                    problem_key = prob_key
                    break

    config = FIELDS_CONFIG.get(problem_key, {})
    photo_required = config.get('photo_required', True)

    if status in [TicketStatus.NEW, TicketStatus.IN_PROGRESS, TicketStatus.ON_HOLD]:
        keyboard.append([InlineKeyboardButton(BTN_EDIT_DESC, callback_data="edit_description")])

        if photo_required:
            if ticket.get('photo'):
                keyboard.append([InlineKeyboardButton(BTN_CHANGE_PHOTO, callback_data="edit_photo")])
            else:
                keyboard.append([InlineKeyboardButton(BTN_ADD_PHOTO, callback_data="add_photo")])

        if ticket.get('additional_data_name'):
            additional_name = ticket['additional_data_name']
            if additional_name:
                additional_name_lower = additional_name[0].lower() + additional_name[1:]
                keyboard.append([InlineKeyboardButton(f"Изменить {additional_name_lower}",
                                                      callback_data="edit_additional_data")])

        keyboard.append([InlineKeyboardButton(BTN_CLOSE_TICKET, callback_data="close_ticket")])

    elif status == TicketStatus.RESOLVED:
        keyboard.append([InlineKeyboardButton(BTN_CONFIRM_SOLUTION, callback_data="confirm_resolved")])
        keyboard.append([InlineKeyboardButton(BTN_REJECT_SOLUTION, callback_data="reject_resolved")])

    elif status in [TicketStatus.CLOSED, TicketStatus.REJECTED]:
        keyboard.append([InlineKeyboardButton(BTN_REOPEN, callback_data="reopen_ticket")])

    keyboard.append([InlineKeyboardButton(BTN_BACK, callback_data="back_to_tickets")])
    return InlineKeyboardMarkup(keyboard)


def get_input_back_keyboard(back_callback='back_to_main'):
    keyboard = [
        [InlineKeyboardButton(BTN_BACK, callback_data=back_callback)]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_skip_keyboard(show_forward=False):
    keyboard = []
    keyboard.append([InlineKeyboardButton(BTN_SKIP, callback_data="skip_photo")])

    nav_buttons = []
    nav_buttons.append(InlineKeyboardButton(BTN_BACK, callback_data="back_to_description"))
    if show_forward:
        nav_buttons.append(InlineKeyboardButton(BTN_FORWARD, callback_data="forward_from_photo"))
    keyboard.append(nav_buttons)

    return InlineKeyboardMarkup(keyboard)


def get_input_navigation_keyboard(show_forward=False, back_callback='back_to_main',
                                  forward_callback='forward_from_field'):
    keyboard = []
    nav_buttons = []
    nav_buttons.append(InlineKeyboardButton(BTN_BACK, callback_data=back_callback))
    if show_forward:
        nav_buttons.append(InlineKeyboardButton(BTN_FORWARD, callback_data=forward_callback))
    keyboard.append(nav_buttons)
    return InlineKeyboardMarkup(keyboard)


def get_data_confirmation_keyboard(fullname, department, contact):
    keyboard = [
        [InlineKeyboardButton(BTN_EDIT_FULLNAME, callback_data="edit_fullname")],
        [InlineKeyboardButton(BTN_EDIT_DEPT, callback_data="edit_department")],
        [InlineKeyboardButton(BTN_EDIT_CONTACT, callback_data="edit_contact")],
        [InlineKeyboardButton(BTN_CONFIRM, callback_data="confirm_data")],
        [InlineKeyboardButton(BTN_BACK, callback_data="back_from_confirmation")]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_ticket_preview_keyboard(ticket_data):
    from config import FIELDS_CONFIG

    problem_key = ticket_data.get('problem_key')
    config = FIELDS_CONFIG.get(problem_key, {})
    photo_required = config.get('photo_required', True)

    keyboard = [
        [InlineKeyboardButton(BTN_EDIT_DESC, callback_data="preview_edit_description")],
    ]

    if photo_required:
        if ticket_data.get('photo'):
            keyboard.append([InlineKeyboardButton(BTN_CHANGE_PHOTO, callback_data="preview_edit_photo")])
        else:
            keyboard.append([InlineKeyboardButton(BTN_ADD_PHOTO, callback_data="preview_add_photo")])

    if ticket_data.get('additional_data_name'):
        additional_name = ticket_data['additional_data_name']
        if additional_name:
            additional_name_lower = additional_name[0].lower() + additional_name[1:]
            keyboard.append([InlineKeyboardButton(f"Изменить {additional_name_lower}",
                                                  callback_data="preview_edit_additional")])

    keyboard.append([InlineKeyboardButton(BTN_CONFIRM, callback_data="confirm_ticket_creation")])
    keyboard.append([InlineKeyboardButton(BTN_BACK, callback_data="back_to_personal_data")])

    return InlineKeyboardMarkup(keyboard)
