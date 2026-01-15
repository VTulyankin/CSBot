from telegram import Update, ChatMember
from telegram.ext import ContextTypes, ConversationHandler
import logging
from datetime import datetime
from tokens import ADMIN_GROUP_ID, ADMIN_ID
from admin.messages_admin import *
from admin.keyboards_admin import *
from database import TicketDatabase
from ticket_status import (
    get_user_notification_text,
    get_admin_notification_text,
    get_status_text,
    get_status_emoji,
    get_admin_name,
    can_change_status,
    TicketStatus
)
from message_manager import MessageManager

db = TicketDatabase()
logger = logging.getLogger(__name__)

ADMIN_CACHE = set()


def is_admin_check(user_id: int) -> bool:
    if ADMIN_ID and user_id == ADMIN_ID:
        return True
    return user_id in ADMIN_CACHE


async def handle_chat_member_update(update: Update, context: ContextTypes.DEFAULT_TYPE):
    my_chat_member = update.my_chat_member
    if not my_chat_member:
        return

    chat = my_chat_member.chat
    new_status = my_chat_member.new_chat_member.status
    old_status = my_chat_member.old_chat_member.status

    if chat.type not in ['group', 'supergroup']:
        return

    if old_status in [ChatMember.LEFT, ChatMember.BANNED] and new_status in [ChatMember.MEMBER,
                                                                             ChatMember.ADMINISTRATOR]:
        chat_id = chat.id

        if ADMIN_GROUP_ID == 0:
            text = BOT_SETUP_NOT_CONFIGURED.format(chat_id=chat_id)
            msg = await context.bot.send_message(
                chat_id=chat_id,
                text=text,
                parse_mode='Markdown'
            )

            if 'group_setup_info' not in context.bot_data:
                context.bot_data['group_setup_info'] = {}
            context.bot_data['group_setup_info'] = {
                'chat_id': chat_id,
                'message_id': msg.message_id
            }
            logger.info(f"Бот добавлен в группу {chat_id}, отправлено сообщение с инструкцией")


async def initialize_admin_cache(application):
    from tokens import ADMIN_GROUP_ID

    if ADMIN_GROUP_ID and ADMIN_GROUP_ID != 0:
        try:
            admins = await application.bot.get_chat_administrators(ADMIN_GROUP_ID)
            for admin in admins:
                if not admin.user.is_bot:
                    ADMIN_CACHE.add(admin.user.id)
            logger.info(f"Кэш администраторов обновлен: {len(ADMIN_CACHE)} администраторов")
        except Exception as e:
            logger.error(f"Ошибка обновления кэша администраторов: {e}")

        if 'group_setup_info' in application.bot_data:
            setup_info = application.bot_data['group_setup_info']
            saved_chat_id = setup_info.get('chat_id')
            message_id = setup_info.get('message_id')

            if saved_chat_id == ADMIN_GROUP_ID and message_id:
                try:
                    now = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
                    if 'last_check_time' not in application.bot_data:
                        application.bot_data['last_check_time'] = now

                    text = BOT_SETUP_CONFIGURED.format(
                        chat_id=ADMIN_GROUP_ID,
                        last_restart=now,
                        last_check=application.bot_data['last_check_time']
                    )
                    await application.bot.edit_message_text(
                        chat_id=ADMIN_GROUP_ID,
                        message_id=message_id,
                        text=text,
                        reply_markup=get_bot_check_keyboard(),
                        parse_mode='Markdown'
                    )
                    logger.info(f"Сообщение о настройке бота обновлено в группе {ADMIN_GROUP_ID}")
                except Exception as e:
                    logger.error(f"Ошибка обновления сообщения о настройке: {e}")


async def send_ticket_to_admin(context: ContextTypes.DEFAULT_TYPE, ticket: dict):
    target_chat_id = ADMIN_ID if ADMIN_ID else ADMIN_GROUP_ID
    if not target_chat_id or target_chat_id == 0:
        logger.warning("ADMIN_GROUP_ID и ADMIN_ID не настроены. Заявки не отправляются.")
        return

    message_text = get_group_ticket_notification(ticket)
    keyboard = get_group_ticket_keyboard(ticket['id'])

    try:
        if ticket.get('photo'):
            msg = await context.bot.send_photo(
                chat_id=target_chat_id,
                photo=ticket['photo'],
                caption=message_text,
                reply_markup=keyboard
            )
        else:
            msg = await context.bot.send_message(
                chat_id=target_chat_id,
                text=message_text,
                reply_markup=keyboard
            )

        db.update_group_message_id(ticket['id'], msg.message_id)
    except Exception as e:
        logger.error(f"Ошибка отправки заявки #{ticket['id']}: {e}")


async def update_group_message(context: ContextTypes.DEFAULT_TYPE, ticket: dict):
    target_chat_id = ADMIN_ID if ADMIN_ID else ADMIN_GROUP_ID
    if not target_chat_id or target_chat_id == 0:
        return

    group_message_id = ticket.get('group_message_id')
    if not group_message_id:
        return

    assigned_admins = ticket.get('assigned_admins', [])
    assigned_admin_names = []
    for admin_id in assigned_admins:
        admin_name = await get_admin_name(admin_id, context)
        assigned_admin_names.append(admin_name)

    assigned_text = ", ".join(assigned_admin_names) if assigned_admin_names else None
    message_text = get_group_ticket_notification(ticket, assigned_text)

    status_emoji = get_status_emoji(ticket['status'])
    status_text = get_status_text(ticket['status'])
    message_text += f"\n\nСтатус: {status_emoji} {status_text}"

    try:
        old_ticket_photo = ticket.get('photo')
        has_photo = old_ticket_photo is not None

        if has_photo:
            try:
                await context.bot.edit_message_caption(
                    chat_id=target_chat_id,
                    message_id=group_message_id,
                    caption=message_text
                )
            except Exception as e:
                from telegram import InputMediaPhoto
                await context.bot.edit_message_media(
                    chat_id=target_chat_id,
                    message_id=group_message_id,
                    media=InputMediaPhoto(media=old_ticket_photo, caption=message_text)
                )
        else:
            await context.bot.edit_message_text(
                chat_id=target_chat_id,
                message_id=group_message_id,
                text=message_text
            )
    except Exception as e:
        try:
            if ticket.get('photo'):
                msg = await context.bot.send_photo(
                    chat_id=target_chat_id,
                    photo=ticket['photo'],
                    caption=message_text,
                    reply_markup=get_group_ticket_keyboard(ticket['id'])
                )
            else:
                msg = await context.bot.send_message(
                    chat_id=target_chat_id,
                    text=message_text,
                    reply_markup=get_group_ticket_keyboard(ticket['id'])
                )

            db.update_group_message_id(ticket['id'], msg.message_id)
        except Exception as e2:
            logger.error(f"Ошибка отправки нового сообщения: {e2}")


async def notify_user(context: ContextTypes.DEFAULT_TYPE, user_id: int, message: str):
    try:
        await context.bot.send_message(chat_id=user_id, text=message)
    except Exception as e:
        logger.error(f"Ошибка отправки уведомления пользователю {user_id}: {e}")


async def notify_admins(context: ContextTypes.DEFAULT_TYPE, admin_ids: list, message: str):
    for admin_id in admin_ids:
        try:
            await context.bot.send_message(chat_id=admin_id, text=message)
        except Exception as e:
            logger.error(f"Ошибка отправки уведомления администратору {admin_id}: {e}")


async def notify_admins_about_user_changes(context: ContextTypes.DEFAULT_TYPE, ticket_id: int, change_type: str,
                                           old_value=None, new_value=None):
    ticket = db.get_ticket(ticket_id)
    if not ticket:
        return

    assigned_admins = ticket.get('assigned_admins', [])
    if not assigned_admins:
        return

    change_messages = {
        'description': ADMIN_CHANGE_DESCRIPTION.format(ticket_id=ticket_id),
        'photo_changed': ADMIN_CHANGE_PHOTO.format(ticket_id=ticket_id),
        'photo_added': ADMIN_ADD_PHOTO.format(ticket_id=ticket_id),
        'additional_data': ADMIN_CHANGE_ADDITIONAL.format(
            data_name=old_value.lower() if old_value else 'дополнительные данные',
            ticket_id=ticket_id
        ),
        'status_closed': ADMIN_STATUS_CLOSED_BY_USER.format(ticket_id=ticket_id),
        'status_reopened': ADMIN_STATUS_REOPENED_BY_USER.format(ticket_id=ticket_id),
        'status_confirmed': ADMIN_STATUS_CONFIRMED_BY_USER.format(ticket_id=ticket_id),
        'status_rejected': ADMIN_STATUS_REJECTED_BY_USER.format(ticket_id=ticket_id)
    }

    message = change_messages.get(change_type, ADMIN_CHANGE_IN_TICKET.format(ticket_id=ticket_id))

    if change_type.startswith('status_'):
        status_emoji = get_status_emoji(ticket['status'])
        status_text = get_status_text(ticket['status'])
        message += f"\nСтатус: {status_emoji} {status_text}"

    await notify_admins(context, assigned_admins, message)
    await update_group_message(context, ticket)


async def admin_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id

    if not is_admin_check(user_id):
        return ConversationHandler.END

    if update.message:
        try:
            await update.message.delete()
        except:
            pass

    await MessageManager.delete_notification(context, chat_id)
    await MessageManager.delete_menu(context, chat_id)

    await context.bot.send_message(
        chat_id=chat_id,
        text=ADMIN_WELCOME_MESSAGE
    )

    msg = await context.bot.send_message(
        chat_id=chat_id,
        text=ADMIN_MAIN_MENU,
        reply_markup=get_admin_main_menu()
    )

    context.user_data['menu_message_id'] = msg.message_id
    context.user_data['menu_has_photo'] = False
    MessageManager.update_menu_timestamp(context)

    return ConversationHandler.WAITING


async def admin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user_id = query.from_user.id

    await MessageManager.delete_notification(context, query.message.chat_id)

    if data == "admin_main":
        await MessageManager.update_menu(
            query, context,
            ADMIN_MAIN_MENU,
            get_admin_main_menu()
        )
        return ConversationHandler.WAITING

    elif data == "admin_my_tickets":
        tickets = db.get_admin_tickets(user_id)
        open_statuses = [TicketStatus.NEW, TicketStatus.IN_PROGRESS, TicketStatus.ON_HOLD, TicketStatus.RESOLVED]
        tickets = [t for t in tickets if t['status'] in open_statuses]
        tickets = sorted(tickets, key=lambda x: x['created_at'])

        context.user_data['current_tickets'] = tickets
        context.user_data['tickets_type'] = 'my'

        if not tickets:
            await MessageManager.update_menu(
                query, context,
                ADMIN_NO_TICKETS,
                get_back_to_main_menu_keyboard()
            )
            return ConversationHandler.WAITING

        await MessageManager.update_menu(
            query, context,
            ADMIN_MY_TICKETS_HEADER,
            get_admin_tickets_keyboard(tickets, back_callback="admin_main")
        )
        return ConversationHandler.WAITING

    elif data == "admin_open_tickets":
        open_statuses = [TicketStatus.NEW, TicketStatus.IN_PROGRESS, TicketStatus.ON_HOLD]
        all_tickets = db.get_all_tickets()
        tickets = [t for t in all_tickets if t['status'] in open_statuses]
        tickets = sorted(tickets, key=lambda x: x['created_at'])

        context.user_data['current_tickets'] = tickets
        context.user_data['tickets_type'] = 'open'

        if not tickets:
            await MessageManager.update_menu(
                query, context,
                ADMIN_NO_TICKETS,
                get_back_to_main_menu_keyboard()
            )
            return ConversationHandler.WAITING

        await MessageManager.update_menu(
            query, context,
            ADMIN_OPEN_TICKETS_HEADER,
            get_admin_tickets_keyboard(tickets, back_callback="admin_main")
        )
        return ConversationHandler.WAITING

    elif data == "admin_closed_tickets":
        closed_statuses = [TicketStatus.RESOLVED, TicketStatus.CLOSED, TicketStatus.REJECTED]
        all_tickets = db.get_all_tickets()
        tickets = [t for t in all_tickets if t['status'] in closed_statuses]
        tickets = sorted(tickets, key=lambda x: x['updated_at'], reverse=True)

        context.user_data['current_tickets'] = tickets
        context.user_data['tickets_type'] = 'closed'

        if not tickets:
            await MessageManager.update_menu(
                query, context,
                ADMIN_NO_TICKETS,
                get_back_to_main_menu_keyboard()
            )
            return ConversationHandler.WAITING

        await MessageManager.update_menu(
            query, context,
            ADMIN_CLOSED_TICKETS_HEADER,
            get_admin_tickets_keyboard(tickets, back_callback="admin_main")
        )
        return ConversationHandler.WAITING

    elif data.startswith("admin_page_"):
        page = int(data.split("_")[2])
        tickets = context.user_data.get('current_tickets', [])
        tickets_type = context.user_data.get('tickets_type', 'open')

        header = ADMIN_MY_TICKETS_HEADER if tickets_type == 'my' else \
            ADMIN_OPEN_TICKETS_HEADER if tickets_type == 'open' else \
                ADMIN_CLOSED_TICKETS_HEADER

        await MessageManager.update_menu(
            query, context,
            header,
            get_admin_tickets_keyboard(tickets, page=page, back_callback="admin_main")
        )
        return ConversationHandler.WAITING

    elif data.startswith("admin_ticket_"):
        ticket_id = int(data.split("_")[2])
        ticket = db.get_ticket(ticket_id)

        if not ticket:
            await query.answer("Заявка не найдена", show_alert=True)
            return ConversationHandler.WAITING

        text = await get_admin_ticket_info_text(ticket, context, user_id)
        keyboard = get_admin_ticket_actions_keyboard(ticket, user_id)

        if ticket.get('photo'):
            await MessageManager.update_menu(query, context, text, keyboard, has_photo=True, photo_id=ticket['photo'])
        else:
            await MessageManager.update_menu(query, context, text, keyboard)

        return ConversationHandler.WAITING

    elif data.startswith("admin_assign_"):
        ticket_id = int(data.split("_")[2])
        ticket = db.get_ticket(ticket_id)

        if not ticket:
            await query.answer("Заявка не найдена", show_alert=True)
            return ConversationHandler.WAITING

        assigned_admins = ticket.get('assigned_admins', [])
        if user_id in assigned_admins:
            await query.answer(ADMIN_ALREADY_ASSIGNED_ERROR, show_alert=True)
            return ConversationHandler.WAITING

        db.assign_admin(ticket_id, user_id)

        ticket = db.get_ticket(ticket_id)

        admin_name = await get_admin_name(user_id, context)
        user_message = get_user_notification_text('admin_assigned_with_name', ticket_id=ticket_id,
                                                  admin_name=admin_name)
        await notify_user(context, ticket['user_id'], user_message)

        other_admins = [aid for aid in assigned_admins if aid != user_id]
        if other_admins:
            admin_message = get_admin_notification_text('admin_joined', ticket_id=ticket_id, admin_name=admin_name)
            await notify_admins(context, other_admins, admin_message)

        await update_group_message(context, ticket)

        await query.answer(ADMIN_ASSIGNED_SUCCESS.format(ticket_id=ticket_id))

        text = await get_admin_ticket_info_text(ticket, context, user_id)
        keyboard = get_admin_ticket_actions_keyboard(ticket, user_id)

        if ticket.get('photo'):
            await MessageManager.update_menu(query, context, text, keyboard, has_photo=True, photo_id=ticket['photo'])
        else:
            await MessageManager.update_menu(query, context, text, keyboard)

        return ConversationHandler.WAITING

    elif data.startswith("admin_unassign_"):
        ticket_id = int(data.split("_")[2])
        ticket = db.get_ticket(ticket_id)

        if not ticket:
            await query.answer("Заявка не найдена", show_alert=True)
            return ConversationHandler.WAITING

        assigned_admins = ticket.get('assigned_admins', [])
        if user_id not in assigned_admins:
            await query.answer(ADMIN_NOT_ASSIGNED_ERROR, show_alert=True)
            return ConversationHandler.WAITING

        db.unassign_admin(ticket_id, user_id)

        ticket = db.get_ticket(ticket_id)

        user_message = get_user_notification_text('admin_removed', ticket_id=ticket_id)
        await notify_user(context, ticket['user_id'], user_message)

        await update_group_message(context, ticket)

        await query.answer(ADMIN_UNASSIGNED_SUCCESS.format(ticket_id=ticket_id))

        text = await get_admin_ticket_info_text(ticket, context, user_id)
        keyboard = get_admin_ticket_actions_keyboard(ticket, user_id)

        if ticket.get('photo'):
            await MessageManager.update_menu(query, context, text, keyboard, has_photo=True, photo_id=ticket['photo'])
        else:
            await MessageManager.update_menu(query, context, text, keyboard)

        return ConversationHandler.WAITING

    elif data.startswith("admin_status_"):
        ticket_id = int(data.split("_")[2])
        ticket = db.get_ticket(ticket_id)

        if not ticket:
            await query.answer("Заявка не найдена", show_alert=True)
            return ConversationHandler.WAITING

        assigned_admins = ticket.get('assigned_admins', [])
        is_assigned = user_id in assigned_admins

        text = await get_admin_ticket_info_text(ticket, context, user_id)
        keyboard = get_admin_status_change_keyboard(ticket_id, ticket['status'], is_assigned)

        if ticket.get('photo'):
            await MessageManager.update_menu(query, context, text, keyboard, has_photo=True, photo_id=ticket['photo'])
        else:
            await MessageManager.update_menu(query, context, text, keyboard)

        return ConversationHandler.WAITING

    elif data.startswith("admin_set_status_"):
        parts = data.split("_")
        ticket_id = int(parts[3])
        new_status = parts[4]

        ticket = db.get_ticket(ticket_id)

        if not ticket:
            await query.answer("Заявка не найдена", show_alert=True)
            return ConversationHandler.WAITING

        current_status = ticket['status']
        assigned_admins = ticket.get('assigned_admins', [])
        is_assigned = user_id in assigned_admins

        if current_status not in [TicketStatus.CLOSED, TicketStatus.REJECTED]:
            if not is_assigned:
                await query.answer(ADMIN_TAKE_TICKET_FIRST, show_alert=True)
                return ConversationHandler.WAITING

            if not can_change_status(current_status, new_status):
                await query.answer(ADMIN_STATUS_CHANGE_IMPOSSIBLE, show_alert=True)
                return ConversationHandler.WAITING

        db.update_ticket_status(ticket_id, new_status)
        ticket = db.get_ticket(ticket_id)

        status_text = get_status_text(new_status)
        user_message = get_user_notification_text('status_changed', ticket_id=ticket_id, status=status_text)
        await notify_user(context, ticket['user_id'], user_message)

        admin_name = await get_admin_name(user_id, context)
        admin_message = ADMIN_STATUS_CHANGED_BY_ADMIN.format(
            admin_name=admin_name,
            ticket_id=ticket_id,
            status=status_text
        )
        other_admins = [aid for aid in assigned_admins if aid != user_id]
        if other_admins:
            await notify_admins(context, other_admins, admin_message)

        await update_group_message(context, ticket)

        await query.answer(ADMIN_STATUS_CHANGED.format(ticket_id=ticket_id))

        text = await get_admin_ticket_info_text(ticket, context, user_id)
        keyboard = get_admin_ticket_actions_keyboard(ticket, user_id)

        if ticket.get('photo'):
            await MessageManager.update_menu(query, context, text, keyboard, has_photo=True, photo_id=ticket['photo'])
        else:
            await MessageManager.update_menu(query, context, text, keyboard)

        return ConversationHandler.WAITING

    elif data.startswith("admin_contact_"):
        ticket_id = int(data.split("_")[2])
        ticket = db.get_ticket(ticket_id)

        if not ticket:
            await query.answer("Заявка не найдена", show_alert=True)
            return ConversationHandler.WAITING

        username = ticket.get('username', 'Не указан')
        if username != 'Не указан':
            username = f"@{username}"

        text = ADMIN_CONTACT_INFO.format(
            full_name=ticket['full_name'],
            department=ticket['department'],
            contact=ticket['contact'],
            username=username
        )
        keyboard = get_admin_contact_keyboard(ticket)

        await MessageManager.update_menu(query, context, text, keyboard)
        return ConversationHandler.WAITING

    elif data == "admin_back_to_list":
        tickets = context.user_data.get('current_tickets', [])
        tickets_type = context.user_data.get('tickets_type', 'open')

        header = ADMIN_MY_TICKETS_HEADER if tickets_type == 'my' else \
            ADMIN_OPEN_TICKETS_HEADER if tickets_type == 'open' else \
                ADMIN_CLOSED_TICKETS_HEADER

        await MessageManager.update_menu(
            query, context,
            header,
            get_admin_tickets_keyboard(tickets, back_callback="admin_main")
        )
        return ConversationHandler.WAITING

    return ConversationHandler.WAITING


async def handle_group_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "bot_check_status":
        if ADMIN_GROUP_ID and ADMIN_GROUP_ID != 0:
            now = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
            context.bot_data['last_check_time'] = now

            last_restart = BOT_SETUP_CONFIGURED.split('Последний запуск: ')[1].split('\n')[
                0] if 'Последний запуск: ' in str(query.message.text) else now

            try:
                message_lines = query.message.text.split('\n')
                for line in message_lines:
                    if 'Последний запуск: ' in line:
                        last_restart = line.replace('Последний запуск: ', '')
                        break
            except:
                last_restart = now

            text = BOT_SETUP_CONFIGURED.format(
                chat_id=ADMIN_GROUP_ID,
                last_restart=last_restart,
                last_check=now
            )

            try:
                await query.edit_message_text(
                    text=text,
                    reply_markup=get_bot_check_keyboard(),
                    parse_mode='Markdown'
                )
            except:
                pass

            await query.answer(BOT_CHECK_SUCCESS, show_alert=False)
        return

    if not data.startswith("group_claim_"):
        return

    ticket_id = int(data.split("_")[2])
    user_id = query.from_user.id

    if not is_admin_check(user_id):
        await query.answer("У вас нет прав для выполнения этого действия", show_alert=True)
        return

    ticket = db.get_ticket(ticket_id)
    if not ticket:
        await query.answer("Заявка не найдена", show_alert=True)
        return

    assigned_admins = ticket.get('assigned_admins', [])
    if user_id in assigned_admins:
        await query.answer(ADMIN_ALREADY_ASSIGNED_ERROR, show_alert=True)
        return

    db.assign_admin(ticket_id, user_id)
    ticket = db.get_ticket(ticket_id)

    admin_name = await get_admin_name(user_id, context)
    user_message = get_user_notification_text('admin_assigned_with_name', ticket_id=ticket_id, admin_name=admin_name)
    await notify_user(context, ticket['user_id'], user_message)

    other_admins = [aid for aid in assigned_admins if aid != user_id]
    if other_admins:
        admin_message = get_admin_notification_text('admin_joined', ticket_id=ticket_id, admin_name=admin_name)
        await notify_admins(context, other_admins, admin_message)

    await update_group_message(context, ticket)

    await query.answer(ADMIN_ASSIGNED_SUCCESS.format(ticket_id=ticket_id))
