from enum import Enum
from typing import Optional, List, Dict
import logging
from telegram.ext import ContextTypes

logger = logging.getLogger(__name__)

class TicketStatus:
    NEW = 'new'
    IN_PROGRESS = 'in_progress'
    ON_HOLD = 'on_hold'
    RESOLVED = 'resolved'
    CLOSED = 'closed'
    REJECTED = 'rejected'

STATUS_CONFIG = {
    TicketStatus.NEW: {
        'emoji': '⚪',
        'text': 'Новая заявка',
        'can_transition_to': [TicketStatus.IN_PROGRESS, TicketStatus.REJECTED]
    },
    TicketStatus.IN_PROGRESS: {
        'emoji': '🟡',
        'text': 'На рассмотрении',
        'can_transition_to': [TicketStatus.ON_HOLD, TicketStatus.RESOLVED, TicketStatus.REJECTED]
    },
    TicketStatus.ON_HOLD: {
        'emoji': '🔵',
        'text': 'На паузе',
        'can_transition_to': [TicketStatus.IN_PROGRESS, TicketStatus.RESOLVED, TicketStatus.REJECTED]
    },
    TicketStatus.RESOLVED: {
        'emoji': '🟢',
        'text': 'Решена, требует подтверждения',
        'can_transition_to': [TicketStatus.CLOSED, TicketStatus.IN_PROGRESS]
    },
    TicketStatus.CLOSED: {
        'emoji': '✅',
        'text': 'Решена',
        'can_transition_to': [TicketStatus.IN_PROGRESS, TicketStatus.ON_HOLD]
    },
    TicketStatus.REJECTED: {
        'emoji': '❌',
        'text': 'Отклонена',
        'can_transition_to': [TicketStatus.IN_PROGRESS]
    }
}

def get_status_emoji(status: str) -> str:
    config = STATUS_CONFIG.get(status)
    if config:
        return config['emoji']
    logger.warning(f"Неизвестный статус: {status}")
    return '❓'

def get_status_text(status: str) -> str:
    config = STATUS_CONFIG.get(status)
    if config:
        return config['text']
    logger.warning(f"Неизвестный статус: {status}")
    return 'Неизвестно'

def can_change_status(from_status: str, to_status: str) -> bool:
    config = STATUS_CONFIG.get(from_status)
    if not config:
        logger.warning(f"Неизвестный статус: {from_status}")
        return False
    return to_status in config['can_transition_to']

def get_available_statuses(current_status: str) -> List[str]:
    config = STATUS_CONFIG.get(current_status)
    if config:
        return config['can_transition_to']
    logger.warning(f"Неизвестный статус: {current_status}")
    return []

def get_all_statuses() -> List[str]:
    return list(STATUS_CONFIG.keys())

def is_open_status(status: str) -> bool:
    return status in [TicketStatus.NEW, TicketStatus.IN_PROGRESS, TicketStatus.ON_HOLD, TicketStatus.RESOLVED]

def is_closed_status(status: str) -> bool:
    return status in [TicketStatus.CLOSED, TicketStatus.REJECTED]

def get_user_notification_text(event_type: str, **params) -> str:
    notifications = {
        'admin_assigned': "К вашей заявке #{ticket_id} назначен администратор.",
        'admin_added': "К работе над заявкой #{ticket_id} подключился ещё один администратор.",
        'admin_removed': "Администратор снят с заявки #{ticket_id}.",
        'status_changed': "Статус заявки #{ticket_id} изменён на: {status}",
        'admin_assigned_with_name': "К вашей заявке #{ticket_id} назначен администратор.\nАдминистратор {admin_name} свяжется с вами.",
        'admin_added_with_name': "К работе над заявкой #{ticket_id} подключился ещё один администратор.\nАдминистратор {admin_name} подключился к вашей заявке."
    }
    template = notifications.get(event_type, "")
    if template:
        return template.format(**params)
    logger.warning(f"Неизвестный тип уведомления: {event_type}")
    return ""

def get_admin_notification_text(event_type: str, **params) -> str:
    notifications = {
        'user_confirmed_resolve': "Пользователь подтвердил решение заявки #{ticket_id}",
        'user_rejected_resolve': "Пользователь отклонил решение заявки #{ticket_id}",
        'admin_joined': "К заявке #{ticket_id} подключился администратор {admin_name}"
    }
    template = notifications.get(event_type, "")
    if template:
        return template.format(**params)
    logger.warning(f"Неизвестный тип уведомления: {event_type}")
    return ""

def should_notify_user_on_status_change(from_status: str, to_status: str) -> bool:
    return True

def should_notify_admins_on_status_change(from_status: str, to_status: str) -> bool:
    return to_status in [TicketStatus.CLOSED, TicketStatus.IN_PROGRESS]

def auto_change_status_on_admin_assign(current_status: str) -> Optional[str]:
    if current_status == TicketStatus.NEW:
        return TicketStatus.IN_PROGRESS
    return None

def auto_change_status_on_admin_unassign(current_status: str, remaining_admins_count: int) -> Optional[str]:
    if remaining_admins_count == 0 and current_status == TicketStatus.IN_PROGRESS:
        return TicketStatus.NEW
    return None

async def get_admin_name(admin_id: int, context: ContextTypes.DEFAULT_TYPE) -> str:
    try:
        admin = await context.bot.get_chat(admin_id)
        if admin.username:
            return f"@{admin.username}"
        else:
            name_parts = []
            if admin.first_name:
                name_parts.append(admin.first_name)
            if admin.last_name:
                name_parts.append(admin.last_name)
            return " ".join(name_parts) if name_parts else f"ID{admin_id}"
    except:
        return f"ID{admin_id}"
