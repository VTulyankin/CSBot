from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from ticket_status import get_status_emoji
from buttons_text import *
import math


def get_admin_main_menu():
    keyboard = [
        [InlineKeyboardButton(BTN_MY_TICKETS, callback_data="admin_my_tickets")],
        [InlineKeyboardButton("Открытые заявки", callback_data="admin_open_tickets")],
        [InlineKeyboardButton("Закрытые заявки", callback_data="admin_closed_tickets")]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_back_to_main_menu_keyboard():
    keyboard = [
        [InlineKeyboardButton(BTN_BACK, callback_data="admin_main")]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_admin_tickets_keyboard(tickets, page: int = 0, per_page: int = 5, back_callback: str = "admin_main"):
    keyboard = []
    start = page * per_page
    end = start + per_page

    for ticket in tickets[start:end]:
        status_emoji = get_status_emoji(ticket['status'])
        keyboard.append([InlineKeyboardButton(
            f"{status_emoji} #{ticket['id']} - {ticket['problem'][:25]}...",
            callback_data=f"admin_ticket_{ticket['id']}"
        )])

    total_pages = math.ceil(len(tickets) / per_page)
    if total_pages > 1:
        nav_buttons = []
        if page > 0:
            nav_buttons.append(InlineKeyboardButton(BTN_ARROW_BACK, callback_data=f"admin_page_{page - 1}"))
        nav_buttons.append(InlineKeyboardButton(f"{page + 1}/{total_pages}", callback_data="page_indicator"))
        if end < len(tickets):
            nav_buttons.append(InlineKeyboardButton(BTN_ARROW_FORWARD, callback_data=f"admin_page_{page + 1}"))
        keyboard.append(nav_buttons)

    keyboard.append([InlineKeyboardButton(BTN_BACK, callback_data=back_callback)])
    return InlineKeyboardMarkup(keyboard)


def get_admin_ticket_actions_keyboard(ticket, admin_id):
    keyboard = []
    assigned_admins = ticket.get('assigned_admins', [])
    is_assigned = admin_id in assigned_admins

    if not is_assigned:
        keyboard.append([InlineKeyboardButton(BTN_TAKE_TICKET, callback_data=f"admin_assign_{ticket['id']}")])
    else:
        keyboard.append([InlineKeyboardButton(BTN_UNASSIGN, callback_data=f"admin_unassign_{ticket['id']}")])
        keyboard.append([InlineKeyboardButton(BTN_CONTACTS, callback_data=f"admin_contact_{ticket['id']}")])
        keyboard.append([InlineKeyboardButton(BTN_CHANGE_STATUS, callback_data=f"admin_status_{ticket['id']}")])

    keyboard.append([InlineKeyboardButton(BTN_BACK, callback_data="admin_back_to_list")])
    return InlineKeyboardMarkup(keyboard)


def get_admin_status_change_keyboard(ticket_id, current_status, is_assigned=False):
    from ticket_status import get_available_statuses, TicketStatus

    keyboard = []

    if current_status in [TicketStatus.CLOSED, TicketStatus.REJECTED]:
        emoji = get_status_emoji(TicketStatus.IN_PROGRESS)
        keyboard.append(
            [InlineKeyboardButton(f"{emoji} Открыть повторно",
                                  callback_data=f"admin_set_status_{ticket_id}_{TicketStatus.IN_PROGRESS}")]
        )
    elif is_assigned:
        available = get_available_statuses(current_status)
        available = [s for s in available if s != TicketStatus.CLOSED]

        status_labels = {
            TicketStatus.IN_PROGRESS: "В работе" if current_status != TicketStatus.ON_HOLD else "Возобновить",
            TicketStatus.ON_HOLD: "Приостановить",
            TicketStatus.RESOLVED: "Решено",
            TicketStatus.REJECTED: "Отклонить"
        }

        for status in available:
            emoji = get_status_emoji(status)
            label = status_labels.get(status, status)
            keyboard.append(
                [InlineKeyboardButton(f"{emoji} {label}", callback_data=f"admin_set_status_{ticket_id}_{status}")]
            )

    keyboard.append([InlineKeyboardButton(BTN_BACK, callback_data=f"admin_ticket_{ticket_id}")])
    return InlineKeyboardMarkup(keyboard)


def get_admin_contact_keyboard(ticket):
    keyboard = [
        [InlineKeyboardButton(BTN_WRITE_PM, url=f"tg://user?id={ticket['user_id']}")],
        [InlineKeyboardButton(BTN_BACK, callback_data=f"admin_ticket_{ticket['id']}")]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_group_ticket_keyboard(ticket_id):
    keyboard = [
        [InlineKeyboardButton(BTN_TAKE_TICKET, callback_data=f"group_claim_{ticket_id}")]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_admin_assign_confirm_keyboard(ticket_id):
    keyboard = [[
        InlineKeyboardButton(BTN_CONFIRM, callback_data=f"admin_confirm_assign_{ticket_id}"),
        InlineKeyboardButton(BTN_CANCEL, callback_data=f"admin_cancel_assign_{ticket_id}")
    ]]
    return InlineKeyboardMarkup(keyboard)


def get_bot_check_keyboard():
    keyboard = [
        [InlineKeyboardButton("Проверить работу", callback_data="bot_check_status")]
    ]
    return InlineKeyboardMarkup(keyboard)
