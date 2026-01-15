from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
import logging
import re
from config import TREE, INSTRUCTIONS, FIELDS_CONFIG
from database import TicketDatabase
from user.keyboards_user import *
from user.messages_user import *
from message_manager import MessageManager

db = TicketDatabase()
logger = logging.getLogger(__name__)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id

    if update.message:
        try:
            await update.message.delete()
        except:
            pass

    await MessageManager.delete_notification(context, chat_id)
    await MessageManager.delete_menu(context, chat_id)

    db.delete_user_draft_tickets(user_id)

    await context.bot.send_message(
        chat_id=chat_id,
        text=WELCOME_MESSAGE
    )

    msg = await context.bot.send_message(
        chat_id=chat_id,
        text=MAIN_MENU_MESSAGE,
        reply_markup=get_main_menu()
    )

    user_profile = db.get_user_profile(user_id)

    menu_data = {
        'menu_message_id': msg.message_id,
        'menu_has_photo': False
    }

    context.user_data.clear()
    context.user_data.update(menu_data)

    if user_profile:
        context.user_data['fullname'] = user_profile['full_name']
        context.user_data['department'] = user_profile['department']
        context.user_data['contact'] = user_profile['contact']

    MessageManager.update_menu_timestamp(context)
    return ConversationHandler.WAITING


async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id

    if update.message:
        try:
            await update.message.delete()
        except:
            pass

    await MessageManager.delete_notification(context, chat_id)
    await MessageManager.delete_menu(context, chat_id)

    db.delete_user_draft_tickets(user_id)

    msg = await context.bot.send_message(
        chat_id=chat_id,
        text=MAIN_MENU_MESSAGE,
        reply_markup=get_main_menu()
    )

    user_profile = db.get_user_profile(user_id)

    menu_data = {
        'menu_message_id': msg.message_id,
        'menu_has_photo': False
    }

    context.user_data.clear()
    context.user_data.update(menu_data)

    if user_profile:
        context.user_data['fullname'] = user_profile['full_name']
        context.user_data['department'] = user_profile['department']
        context.user_data['contact'] = user_profile['contact']

    MessageManager.update_menu_timestamp(context)
    return ConversationHandler.WAITING


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data
    user_id = query.from_user.id

    await MessageManager.delete_notification(context, query.message.chat_id)

    if context.user_data.get('viewing_from_notification'):
        if data.startswith('back'):
            context.user_data['viewing_from_notification'] = False

    if data == 'back_to_main':
        db.delete_user_draft_tickets(user_id)

        user_profile = db.get_user_profile(user_id)

        menu_data = {
            'menu_message_id': context.user_data.get('menu_message_id'),
            'menu_updated_at': context.user_data.get('menu_updated_at'),
            'menu_has_photo': context.user_data.get('menu_has_photo')
        }

        context.user_data.clear()
        context.user_data.update({k: v for k, v in menu_data.items() if v is not None})

        if user_profile:
            context.user_data['fullname'] = user_profile['full_name']
            context.user_data['department'] = user_profile['department']
            context.user_data['contact'] = user_profile['contact']

        await MessageManager.update_menu(
            query, context,
            MAIN_MENU_MESSAGE,
            get_main_menu()
        )
        return ConversationHandler.WAITING

    elif data == 'create_ticket':
        await MessageManager.update_menu(
            query, context,
            SELECT_CATEGORY_MESSAGE,
            get_categories_keyboard()
        )
        return ConversationHandler.WAITING

    elif data == 'my_tickets':
        user_tickets = db.get_user_tickets(user_id)

        if not user_tickets:
            await MessageManager.update_menu(
                query, context,
                NO_OPEN_TICKETS,
                get_back_keyboard()
            )
            return ConversationHandler.WAITING

        context.user_data['tickets_list'] = user_tickets

        await MessageManager.update_menu(
            query, context,
            MY_TICKETS_HEADER,
            get_inline_tickets_keyboard(user_tickets)
        )
        return ConversationHandler.WAITING

    elif data.startswith('cat_'):
        idx = int(data.split('_')[1])
        categories = list(TREE.keys())
        category = categories[idx]

        context.user_data['category'] = category

        await MessageManager.update_menu(
            query, context,
            SELECT_ISSUE_TYPE_MESSAGE.format(category=category),
            get_issue_types_keyboard(category)
        )
        return ConversationHandler.WAITING

    elif data == 'back_to_categories':
        await MessageManager.update_menu(
            query, context,
            SELECT_CATEGORY_MESSAGE,
            get_categories_keyboard()
        )
        return ConversationHandler.WAITING

    elif data.startswith('issue_'):
        idx = int(data.split('_')[1])
        category = context.user_data.get('category')
        issue_types = list(TREE.get(category, {}).keys())
        issue_type = issue_types[idx]

        context.user_data['issue_type'] = issue_type

        await MessageManager.update_menu(
            query, context,
            SELECT_PROBLEM_MESSAGE.format(issue_type=issue_type),
            get_problems_keyboard(category, issue_type)
        )
        return ConversationHandler.WAITING

    elif data == 'back_to_issue_types':
        category = context.user_data.get('category')

        await MessageManager.update_menu(
            query, context,
            SELECT_ISSUE_TYPE_MESSAGE.format(category=category),
            get_issue_types_keyboard(category)
        )
        return ConversationHandler.WAITING

    elif data.startswith('prob_'):
        return await handle_problem_selection(query, context, int(data.split('_')[1]))

    elif data == 'back_to_problems':
        category = context.user_data.get('category')
        issue_type = context.user_data.get('issue_type')

        await MessageManager.update_menu(
            query, context,
            SELECT_PROBLEM_MESSAGE.format(issue_type=issue_type),
            get_problems_keyboard(category, issue_type)
        )
        return ConversationHandler.WAITING

    elif data == 'problem_solved':
        await MessageManager.update_menu(
            query, context,
            PROBLEM_SOLVED_MESSAGE,
            get_main_menu()
        )

        menu_data = {
            'menu_message_id': context.user_data.get('menu_message_id'),
            'menu_updated_at': context.user_data.get('menu_updated_at'),
            'menu_has_photo': context.user_data.get('menu_has_photo')
        }

        context.user_data.clear()
        context.user_data.update({k: v for k, v in menu_data.items() if v is not None})

        return ConversationHandler.WAITING

    elif data == 'create_ticket_from_instructions':
        return await create_draft_and_request_description(query, context)

    elif data.startswith('ticket_'):
        ticket_id = int(data.split('_')[1])
        return await show_ticket_details(query, context, ticket_id)

    elif data.startswith('page_'):
        page = int(data.split('_')[1])
        tickets = context.user_data.get('tickets_list', [])

        await MessageManager.update_menu(
            query, context,
            MY_TICKETS_HEADER,
            get_inline_tickets_keyboard(tickets, page=page)
        )
        return ConversationHandler.WAITING

    elif data == 'page_indicator':
        await query.answer()
        return ConversationHandler.WAITING

    elif data == 'back_to_tickets':
        user_tickets = db.get_user_tickets(user_id)

        if not user_tickets:
            await MessageManager.update_menu(
                query, context,
                NO_OPEN_TICKETS,
                get_back_keyboard()
            )
        else:
            context.user_data['tickets_list'] = user_tickets
            await MessageManager.update_menu(
                query, context,
                MY_TICKETS_HEADER,
                get_inline_tickets_keyboard(user_tickets)
            )

        return ConversationHandler.WAITING

    elif data in ['edit_description', 'add_photo', 'edit_photo', 'edit_additional_data']:
        return await handle_edit_ticket_action(query, context, data)

    elif data == 'close_ticket':
        return await close_ticket(query, context)

    elif data == 'reopen_ticket':
        return await reopen_ticket(query, context)

    elif data == 'confirm_resolved':
        return await confirm_ticket_resolved(query, context)

    elif data == 'reject_resolved':
        return await reject_ticket_resolved(query, context)

    elif data in ['edit_fullname', 'edit_department', 'edit_contact']:
        return await handle_edit_personal_data(query, context, data)

    elif data == 'confirm_data':
        return await show_ticket_preview(query, context)

    elif data == 'back_from_confirmation':
        return await back_to_previous_from_confirmation(query, context)

    elif data == 'back_from_description':
        return await back_from_description(query, context)

    elif data == 'skip_photo':
        context.user_data['photo'] = None
        return await proceed_to_additional_or_personal(query, context)

    elif data == 'back_to_description':
        return await request_description(query, context, show_forward='description' in context.user_data)

    elif data == 'back_to_photo':
        problem_key = context.user_data.get('problem_key')
        config = FIELDS_CONFIG.get(problem_key, {})

        if config.get('photo_required', True):
            return await request_photo(query, context, show_forward='photo' in context.user_data)
        else:
            return await request_description(query, context, show_forward=True)

    elif data == 'back_to_additional':
        problem_key = context.user_data.get('problem_key')
        config = FIELDS_CONFIG.get(problem_key, {})

        if config.get('photo_required', True):
            return await request_photo(query, context, show_forward=True)
        else:
            return await request_description(query, context, show_forward=True)

    elif data == 'back_to_fullname':
        return await back_to_fullname(query, context)

    elif data == 'back_to_department':
        return await back_to_department(query, context)

    elif data == 'back_to_personal_data':
        return await show_user_data_confirmation(query, context)

    elif data == 'cancel_input':
        if all(k in context.user_data for k in ['fullname', 'department', 'contact']):
            return await show_user_data_confirmation(query, context)
        else:
            return await back_to_previous_from_confirmation(query, context)

    elif data.startswith('forward_from_'):
        return await handle_forward_navigation(query, context, data)

    elif data.startswith('preview_'):
        return await handle_preview_actions(query, context, data)

    elif data == 'confirm_ticket_creation':
        return await confirm_ticket_creation(query, context)

    return ConversationHandler.WAITING


async def handle_text_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = update.effective_user.id

    try:
        await update.message.delete()
    except:
        pass

    await MessageManager.delete_notification(context, update.effective_chat.id)

    waiting_for = context.user_data.get('waiting_for')

    if waiting_for == 'description':
        context.user_data['description'] = text
        return await proceed_to_photo_or_additional_text(update, context)

    elif waiting_for == 'fullname':
        return await process_fullname_input(update, context, text)

    elif waiting_for == 'department':
        context.user_data['department'] = text

        if context.user_data.get('editing_personal_data'):
            return await show_user_data_confirmation_text(update, context)

        return await proceed_to_contact_text(update, context)

    elif waiting_for == 'contact':
        return await process_contact_input(update, context, text)

    elif waiting_for == 'additional_data':
        return await process_additional_data_input(update, context, text)

    elif waiting_for in ['edit_description', 'edit_additional_data']:
        return await process_edit_ticket_text(update, context, text, waiting_for)

    elif waiting_for in ['preview_edit_description', 'preview_edit_additional']:
        return await process_preview_edit_text(update, context, text, waiting_for)

    return ConversationHandler.WAITING


async def handle_photo_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        await update.message.delete()
    except:
        pass

    await MessageManager.delete_notification(context, update.effective_chat.id)

    photo = update.message.photo[-1].file_id
    waiting_for = context.user_data.get('waiting_for')

    if waiting_for == 'photo':
        context.user_data['photo'] = photo
        return await proceed_to_additional_or_personal_text(update, context)

    elif waiting_for == 'edit_photo':
        ticket_id = context.user_data.get('viewing_ticket_id')
        ticket = db.get_ticket(ticket_id)
        old_photo = ticket.get('photo') if ticket else None

        db.update_ticket_photo(ticket_id, photo)

        from admin.handlers_admin import notify_admins_about_user_changes

        if old_photo and old_photo != photo:
            await notify_admins_about_user_changes(context, ticket_id, 'photo_changed')
        elif not old_photo:
            await notify_admins_about_user_changes(context, ticket_id, 'photo_added')

        return await show_editing_ticket_text(update, context)

    elif waiting_for == 'preview_edit_photo' or waiting_for == 'preview_add_photo':
        context.user_data['photo'] = photo
        return await show_ticket_preview_text(update, context)

    return ConversationHandler.WAITING


async def handle_problem_selection(query, context, idx):
    category = context.user_data.get('category')
    issue_type = context.user_data.get('issue_type')
    problems = list(TREE.get(category, {}).get(issue_type, {}).items())
    problem_key, problem_name = problems[idx]

    old_problem_key = context.user_data.get('problem_key')

    if old_problem_key != problem_key:
        keys_to_remove = ['description', 'photo', 'additional_data_name',
                          'additional_data_value', 'waiting_for']
        for key in keys_to_remove:
            context.user_data.pop(key, None)

    context.user_data['problem'] = problem_name
    context.user_data['problem_key'] = problem_key

    instruction = INSTRUCTIONS.get(problem_key)

    if instruction:
        await MessageManager.update_menu(
            query, context,
            instruction,
            get_instructions_keyboard()
        )
        return ConversationHandler.WAITING
    else:
        return await create_draft_and_request_description(query, context)


async def create_draft_and_request_description(query, context):
    user_id = query.from_user.id

    user_profile = db.get_user_profile(user_id)

    if user_profile:
        context.user_data['fullname'] = user_profile['full_name']
        context.user_data['department'] = user_profile['department']
        context.user_data['contact'] = user_profile['contact']

    keyboard = get_input_navigation_keyboard(
        show_forward='description' in context.user_data,
        back_callback="back_from_description",
        forward_callback="forward_from_description"
    )

    await MessageManager.update_menu(
        query, context,
        DESCRIBE_PROBLEM_MESSAGE,
        keyboard
    )

    context.user_data['waiting_for'] = 'description'
    return ConversationHandler.WAITING


async def proceed_to_photo_or_additional_text(update, context):
    problem_key = context.user_data.get('problem_key')
    config = FIELDS_CONFIG.get(problem_key, {})

    if config.get('photo_required', True):
        keyboard = get_skip_keyboard(show_forward='photo' in context.user_data)

        await MessageManager.update_menu_text(
            update, context,
            SEND_PHOTO_MESSAGE,
            keyboard
        )

        context.user_data['waiting_for'] = 'photo'
        return ConversationHandler.WAITING
    else:
        return await proceed_to_additional_or_personal_text(update, context)


async def proceed_to_additional_or_personal(query, context):
    problem_key = context.user_data.get('problem_key')
    config = FIELDS_CONFIG.get(problem_key, {})
    additional_data = config.get('additional_data')

    if additional_data:
        return await request_additional_data(query, context, show_forward='additional_data_value' in context.user_data)
    else:
        user_profile = db.get_user_profile(query.from_user.id)

        if user_profile and all(k in context.user_data for k in ['fullname', 'department', 'contact']):
            return await show_user_data_confirmation(query, context)

        return await proceed_to_fullname(query, context)


async def proceed_to_additional_or_personal_text(update, context):
    problem_key = context.user_data.get('problem_key')
    config = FIELDS_CONFIG.get(problem_key, {})
    additional_data = config.get('additional_data')

    if additional_data:
        return await request_additional_data_text(update, context,
                                                  show_forward='additional_data_value' in context.user_data)
    else:
        user_profile = db.get_user_profile(update.effective_user.id)

        if user_profile and all(k in context.user_data for k in ['fullname', 'department', 'contact']):
            return await show_user_data_confirmation_text(update, context)

        return await proceed_to_fullname_text(update, context)


async def request_additional_data(query, context, show_forward=False):
    problem_key = context.user_data.get('problem_key')
    config = FIELDS_CONFIG.get(problem_key, {})
    additional_data = config.get('additional_data')

    if additional_data:
        prompt = additional_data.get('prompt', '')

        keyboard = get_input_navigation_keyboard(
            show_forward=show_forward,
            back_callback="back_to_additional",
            forward_callback="forward_from_additional"
        )

        await MessageManager.update_menu(
            query, context,
            prompt,
            keyboard
        )

        context.user_data['waiting_for'] = 'additional_data'
        return ConversationHandler.WAITING

    return ConversationHandler.WAITING


async def request_additional_data_text(update, context, show_forward=False):
    problem_key = context.user_data.get('problem_key')
    config = FIELDS_CONFIG.get(problem_key, {})
    additional_data = config.get('additional_data')

    if additional_data:
        prompt = additional_data.get('prompt', '')

        keyboard = get_input_navigation_keyboard(
            show_forward=show_forward,
            back_callback="back_to_additional",
            forward_callback="forward_from_additional"
        )

        await MessageManager.update_menu_text(
            update, context,
            prompt,
            keyboard
        )

        context.user_data['waiting_for'] = 'additional_data'
        return ConversationHandler.WAITING

    return ConversationHandler.WAITING


async def process_additional_data_input(update, context, text):
    problem_key = context.user_data.get('problem_key')
    config = FIELDS_CONFIG.get(problem_key, {})
    additional_data = config.get('additional_data')

    if additional_data:
        data_name = additional_data.get('name', 'Дополнительная информация')
        context.user_data['additional_data_name'] = data_name
        context.user_data['additional_data_value'] = text

    user_profile = db.get_user_profile(update.effective_user.id)

    if user_profile and all(k in context.user_data for k in ['fullname', 'department', 'contact']):
        return await show_user_data_confirmation_text(update, context)

    return await proceed_to_fullname_text(update, context)


async def proceed_to_fullname(query, context):
    show_forward = 'fullname' in context.user_data

    keyboard = get_input_navigation_keyboard(
        show_forward=show_forward,
        back_callback="back_to_additional",
        forward_callback="forward_from_fullname"
    )

    await MessageManager.update_menu(
        query, context,
        INPUT_FULL_NAME_MESSAGE,
        keyboard
    )

    context.user_data['waiting_for'] = 'fullname'
    return ConversationHandler.WAITING


async def proceed_to_fullname_text(update, context):
    show_forward = 'fullname' in context.user_data

    keyboard = get_input_navigation_keyboard(
        show_forward=show_forward,
        back_callback="back_to_additional",
        forward_callback="forward_from_fullname"
    )

    await MessageManager.update_menu_text(
        update, context,
        INPUT_FULL_NAME_MESSAGE,
        keyboard
    )

    context.user_data['waiting_for'] = 'fullname'
    return ConversationHandler.WAITING


async def process_fullname_input(update, context, text):
    words = text.split()

    if len(words) < 2 or not all(word.replace('-', '').replace(' ', '').isalpha() for word in words):
        await MessageManager.update_menu_text(
            update, context,
            ERROR_INVALID_FULL_NAME,
            get_input_back_keyboard('back_to_fullname')
        )

        context.user_data['waiting_for'] = 'fullname'
        return ConversationHandler.WAITING

    context.user_data['fullname'] = text

    if context.user_data.get('editing_personal_data'):
        return await show_user_data_confirmation_text(update, context)

    return await proceed_to_department_text(update, context)


async def proceed_to_department_text(update, context):
    show_forward = 'department' in context.user_data

    keyboard = get_input_navigation_keyboard(
        show_forward=show_forward,
        back_callback="back_to_fullname",
        forward_callback="forward_from_department"
    )

    await MessageManager.update_menu_text(
        update, context,
        INPUT_DEPARTMENT_MESSAGE,
        keyboard
    )

    context.user_data['waiting_for'] = 'department'
    return ConversationHandler.WAITING


async def proceed_to_contact_text(update, context):
    show_forward = 'contact' in context.user_data

    keyboard = get_input_navigation_keyboard(
        show_forward=show_forward,
        back_callback="back_to_department",
        forward_callback="forward_from_contact"
    )

    await MessageManager.update_menu_text(
        update, context,
        INPUT_CONTACT_MESSAGE,
        keyboard
    )

    context.user_data['waiting_for'] = 'contact'
    return ConversationHandler.WAITING


async def process_contact_input(update, context, text):
    phone_pattern = r'^(\+7|8)\d{10}$'
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'

    if not (re.match(phone_pattern, text.replace(' ', '').replace('-', '')) or re.match(email_pattern, text)):
        await MessageManager.update_menu_text(
            update, context,
            ERROR_INVALID_CONTACT,
            get_input_back_keyboard('back_to_department')
        )

        context.user_data['waiting_for'] = 'contact'
        return ConversationHandler.WAITING

    context.user_data['contact'] = text

    if context.user_data.get('editing_personal_data'):
        return await show_user_data_confirmation_text(update, context)

    return await show_user_data_confirmation_text(update, context)


async def show_user_data_confirmation(query, context):
    fullname = context.user_data.get('fullname', '')
    department = context.user_data.get('department', '')
    contact = context.user_data.get('contact', '')

    message_text = CHECK_USER_DATA_MESSAGE.format(fullname, department, contact)
    keyboard = get_data_confirmation_keyboard(fullname, department, contact)

    await MessageManager.update_menu(
        query, context,
        message_text,
        keyboard
    )

    context.user_data['waiting_for'] = None
    return ConversationHandler.WAITING


async def show_user_data_confirmation_text(update, context):
    fullname = context.user_data.get('fullname', '')
    department = context.user_data.get('department', '')
    contact = context.user_data.get('contact', '')

    message_text = CHECK_USER_DATA_MESSAGE.format(fullname, department, contact)
    keyboard = get_data_confirmation_keyboard(fullname, department, contact)

    await MessageManager.update_menu_text(
        update, context,
        message_text,
        keyboard
    )

    context.user_data['waiting_for'] = None
    return ConversationHandler.WAITING


async def show_ticket_preview(query, context):
    ticket_data = {
        'problem': context.user_data.get('problem'),
        'problem_key': context.user_data.get('problem_key'),
        'description': context.user_data.get('description'),
        'photo': context.user_data.get('photo'),
        'additional_data_name': context.user_data.get('additional_data_name'),
        'additional_data_value': context.user_data.get('additional_data_value')
    }

    text = get_ticket_preview_text(ticket_data)
    keyboard = get_ticket_preview_keyboard(ticket_data)

    await MessageManager.update_menu(
        query, context,
        text,
        keyboard,
        has_photo=ticket_data.get('photo') is not None,
        photo_id=ticket_data.get('photo')
    )

    context.user_data['waiting_for'] = None
    return ConversationHandler.WAITING


async def show_ticket_preview_text(update, context):
    ticket_data = {
        'problem': context.user_data.get('problem'),
        'problem_key': context.user_data.get('problem_key'),
        'description': context.user_data.get('description'),
        'photo': context.user_data.get('photo'),
        'additional_data_name': context.user_data.get('additional_data_name'),
        'additional_data_value': context.user_data.get('additional_data_value')
    }

    text = get_ticket_preview_text(ticket_data)
    keyboard = get_ticket_preview_keyboard(ticket_data)

    await MessageManager.update_menu_text(
        update, context,
        text,
        keyboard
    )

    context.user_data['waiting_for'] = None
    return ConversationHandler.WAITING


async def confirm_ticket_creation(query, context):
    user_id = query.from_user.id
    username = query.from_user.username or ''
    first_name = query.from_user.first_name or ''
    last_name = query.from_user.last_name or ''

    fullname = context.user_data.get('fullname')
    department = context.user_data.get('department')
    contact = context.user_data.get('contact')
    category = context.user_data.get('category')
    issue_type = context.user_data.get('issue_type')
    problem = context.user_data.get('problem')
    description = context.user_data.get('description')
    photo = context.user_data.get('photo')
    additional_data_name = context.user_data.get('additional_data_name')
    additional_data_value = context.user_data.get('additional_data_value')

    ticket_id = db.create_ticket(
        user_id, username, first_name, last_name,
        category, issue_type, problem,
        description, photo,
        additional_data_name, additional_data_value,
        fullname, department, contact
    )

    if ticket_id:
        db.save_user_profile(user_id, fullname, department, contact)

        ticket = db.get_ticket(ticket_id)

        if ticket:
            from admin.handlers_admin import send_ticket_to_admin
            await send_ticket_to_admin(context, ticket)

        success_message = SUCCESS_TICKET_CREATED.format(ticket_id=ticket_id)

        await MessageManager.update_menu(
            query, context,
            success_message,
            get_back_keyboard(after_ticket_created=True)
        )

        menu_data = {
            'menu_message_id': context.user_data.get('menu_message_id'),
            'menu_updated_at': context.user_data.get('menu_updated_at'),
            'menu_has_photo': context.user_data.get('menu_has_photo')
        }

        context.user_data.clear()
        context.user_data.update({k: v for k, v in menu_data.items() if v is not None})

        if fullname and department and contact:
            context.user_data['fullname'] = fullname
            context.user_data['department'] = department
            context.user_data['contact'] = contact
    else:
        await query.answer(ERROR_TICKET_CREATION, show_alert=True)

    return ConversationHandler.WAITING


async def show_ticket_details(query, context, ticket_id):
    ticket = db.get_ticket(ticket_id)

    if not ticket:
        await query.answer(ERROR_TICKET_NOT_FOUND, show_alert=True)
        return ConversationHandler.WAITING

    context.user_data['viewing_ticket_id'] = ticket_id

    text = get_ticket_info_text(ticket)
    keyboard = get_edit_ticket_keyboard(ticket)

    await MessageManager.update_menu(
        query, context,
        text,
        keyboard,
        has_photo=ticket.get('photo') is not None,
        photo_id=ticket.get('photo')
    )

    return ConversationHandler.WAITING


async def handle_edit_ticket_action(query, context, action):
    ticket_id = context.user_data.get('viewing_ticket_id')

    if action == 'edit_description':
        context.user_data['waiting_for'] = 'edit_description'

        await MessageManager.update_menu(
            query, context,
            INPUT_NEW_DESCRIPTION_MESSAGE,
            get_input_back_keyboard(f'ticket_{ticket_id}')
        )

    elif action in ['edit_photo', 'add_photo']:
        context.user_data['waiting_for'] = 'edit_photo'

        await MessageManager.update_menu(
            query, context,
            INPUT_NEW_PHOTO_MESSAGE,
            get_input_back_keyboard(f'ticket_{ticket_id}')
        )

    elif action == 'edit_additional_data':
        context.user_data['waiting_for'] = 'edit_additional_data'
        ticket = db.get_ticket(ticket_id)
        data_name = ticket.get('additional_data_name', 'Дополнительная информация')

        await MessageManager.update_menu(
            query, context,
            INPUT_NEW_ADDITIONAL_DATA_MESSAGE.format(data_name=data_name),
            get_input_back_keyboard(f'ticket_{ticket_id}')
        )

    return ConversationHandler.WAITING


async def process_edit_ticket_text(update, context, text, action):
    ticket_id = context.user_data.get('viewing_ticket_id')
    ticket = db.get_ticket(ticket_id)

    if not ticket:
        return ConversationHandler.WAITING

    if action == 'edit_description':
        db.update_ticket_description(ticket_id, text)

        from admin.handlers_admin import notify_admins_about_user_changes
        await notify_admins_about_user_changes(context, ticket_id, 'description')

    elif action == 'edit_additional_data':
        data_name = ticket.get('additional_data_name')
        db.update_ticket_additional_data(ticket_id, data_name, text)

        from admin.handlers_admin import notify_admins_about_user_changes
        await notify_admins_about_user_changes(context, ticket_id, 'additional_data', old_value=data_name)

    return await show_editing_ticket_text(update, context)


async def show_editing_ticket_text(update, context):
    ticket_id = context.user_data.get('viewing_ticket_id')
    ticket = db.get_ticket(ticket_id)

    if ticket:
        text = get_ticket_info_text(ticket)
        keyboard = get_edit_ticket_keyboard(ticket)

        await MessageManager.update_menu_text(
            update, context,
            text,
            keyboard
        )

    return ConversationHandler.WAITING


async def close_ticket(query, context):
    from ticket_status import TicketStatus
    from admin.handlers_admin import notify_admins_about_user_changes

    ticket_id = context.user_data.get('viewing_ticket_id')
    db.update_ticket_status(ticket_id, TicketStatus.CLOSED)

    await notify_admins_about_user_changes(context, ticket_id, 'status_closed')

    await MessageManager.update_menu(
        query, context,
        SUCCESS_TICKET_CLOSED.format(ticket_id=ticket_id),
        get_back_keyboard()
    )

    return ConversationHandler.WAITING


async def reopen_ticket(query, context):
    from ticket_status import TicketStatus
    from admin.handlers_admin import notify_admins_about_user_changes

    ticket_id = context.user_data.get('viewing_ticket_id')
    db.update_ticket_status(ticket_id, TicketStatus.IN_PROGRESS)

    await notify_admins_about_user_changes(context, ticket_id, 'status_reopened')

    await MessageManager.update_menu(
        query, context,
        TICKET_REOPENED.format(ticket_id=ticket_id),
        get_back_keyboard()
    )

    return ConversationHandler.WAITING


async def confirm_ticket_resolved(query, context):
    from ticket_status import TicketStatus
    from admin.handlers_admin import notify_admins_about_user_changes

    ticket_id = context.user_data.get('viewing_ticket_id')
    db.update_ticket_status(ticket_id, TicketStatus.CLOSED)

    await notify_admins_about_user_changes(context, ticket_id, 'status_confirmed')

    await MessageManager.update_menu(
        query, context,
        TICKET_CONFIRMED_BY_USER.format(ticket_id=ticket_id),
        get_back_keyboard()
    )

    return ConversationHandler.WAITING


async def reject_ticket_resolved(query, context):
    from ticket_status import TicketStatus
    from admin.handlers_admin import notify_admins_about_user_changes

    ticket_id = context.user_data.get('viewing_ticket_id')
    db.update_ticket_status(ticket_id, TicketStatus.IN_PROGRESS)

    await notify_admins_about_user_changes(context, ticket_id, 'status_rejected')

    await MessageManager.update_menu(
        query, context,
        TICKET_REOPENED_BY_USER.format(ticket_id=ticket_id),
        get_back_keyboard()
    )

    return ConversationHandler.WAITING


async def handle_edit_personal_data(query, context, field):
    context.user_data['editing_personal_data'] = True

    if field == 'edit_fullname':
        context.user_data['waiting_for'] = 'fullname'

        await MessageManager.update_menu(
            query, context,
            INPUT_FULL_NAME_MESSAGE,
            get_input_back_keyboard('cancel_input')
        )

    elif field == 'edit_department':
        context.user_data['waiting_for'] = 'department'

        await MessageManager.update_menu(
            query, context,
            INPUT_DEPARTMENT_MESSAGE,
            get_input_back_keyboard('cancel_input')
        )

    elif field == 'edit_contact':
        context.user_data['waiting_for'] = 'contact'

        await MessageManager.update_menu(
            query, context,
            INPUT_CONTACT_MESSAGE,
            get_input_back_keyboard('cancel_input')
        )

    return ConversationHandler.WAITING


async def back_to_previous_from_confirmation(query, context):
    problem_key = context.user_data.get('problem_key')
    config = FIELDS_CONFIG.get(problem_key, {})
    additional_data = config.get('additional_data')

    if additional_data:
        return await request_additional_data(query, context, show_forward=True)
    elif config.get('photo_required', True):
        return await request_photo(query, context, show_forward=True)
    else:
        return await request_description(query, context, show_forward=True)


async def back_from_description(query, context):
    problem_key = context.user_data.get('problem_key')
    instruction = INSTRUCTIONS.get(problem_key)

    category = context.user_data.get('category')
    issue_type = context.user_data.get('issue_type')

    if instruction:
        await MessageManager.update_menu(
            query, context,
            instruction,
            get_instructions_keyboard()
        )
    else:
        await MessageManager.update_menu(
            query, context,
            SELECT_PROBLEM_MESSAGE.format(issue_type=issue_type),
            get_problems_keyboard(category, issue_type)
        )

    return ConversationHandler.WAITING


async def request_description(query, context, show_forward=False):
    keyboard = get_input_navigation_keyboard(
        show_forward=show_forward,
        back_callback="back_from_description",
        forward_callback="forward_from_description"
    )

    await MessageManager.update_menu(
        query, context,
        DESCRIBE_PROBLEM_MESSAGE,
        keyboard
    )

    context.user_data['waiting_for'] = 'description'
    return ConversationHandler.WAITING


async def request_photo(query, context, show_forward=False):
    keyboard = get_skip_keyboard(show_forward=show_forward)

    await MessageManager.update_menu(
        query, context,
        SEND_PHOTO_MESSAGE,
        keyboard
    )

    context.user_data['waiting_for'] = 'photo'
    return ConversationHandler.WAITING


async def back_to_fullname(query, context):
    return await proceed_to_fullname(query, context)


async def back_to_department(query, context):
    show_forward = 'department' in context.user_data

    keyboard = get_input_navigation_keyboard(
        show_forward=show_forward,
        back_callback="back_to_fullname",
        forward_callback="forward_from_department"
    )

    await MessageManager.update_menu(
        query, context,
        INPUT_DEPARTMENT_MESSAGE,
        keyboard
    )

    context.user_data['waiting_for'] = 'department'
    return ConversationHandler.WAITING


async def handle_forward_navigation(query, context, data):
    if data == 'forward_from_description':
        return await proceed_to_photo_or_additional(query, context)

    elif data == 'forward_from_photo':
        return await proceed_to_additional_or_personal(query, context)

    elif data == 'forward_from_additional':
        user_profile = db.get_user_profile(query.from_user.id)

        if user_profile and all(k in context.user_data for k in ['fullname', 'department', 'contact']):
            return await show_user_data_confirmation(query, context)

        return await proceed_to_fullname(query, context)

    elif data == 'forward_from_fullname':
        return await proceed_to_department(query, context)

    elif data == 'forward_from_department':
        return await proceed_to_contact(query, context)

    elif data == 'forward_from_contact':
        return await show_user_data_confirmation(query, context)

    return ConversationHandler.WAITING


async def proceed_to_photo_or_additional(query, context):
    problem_key = context.user_data.get('problem_key')
    config = FIELDS_CONFIG.get(problem_key, {})

    if config.get('photo_required', True):
        return await request_photo(query, context, show_forward='photo' in context.user_data)
    else:
        return await proceed_to_additional_or_personal(query, context)


async def proceed_to_department(query, context):
    show_forward = 'department' in context.user_data

    keyboard = get_input_navigation_keyboard(
        show_forward=show_forward,
        back_callback="back_to_fullname",
        forward_callback="forward_from_department"
    )

    await MessageManager.update_menu(
        query, context,
        INPUT_DEPARTMENT_MESSAGE,
        keyboard
    )

    context.user_data['waiting_for'] = 'department'
    return ConversationHandler.WAITING


async def proceed_to_contact(query, context):
    show_forward = 'contact' in context.user_data

    keyboard = get_input_navigation_keyboard(
        show_forward=show_forward,
        back_callback="back_to_department",
        forward_callback="forward_from_contact"
    )

    await MessageManager.update_menu(
        query, context,
        INPUT_CONTACT_MESSAGE,
        keyboard
    )

    context.user_data['waiting_for'] = 'contact'
    return ConversationHandler.WAITING


async def handle_preview_actions(query, context, data):
    if data == 'preview_edit_description':
        context.user_data['waiting_for'] = 'preview_edit_description'

        await MessageManager.update_menu(
            query, context,
            INPUT_NEW_DESCRIPTION_MESSAGE,
            get_input_back_keyboard('back_to_personal_data')
        )

    elif data in ['preview_edit_photo', 'preview_add_photo']:
        context.user_data['waiting_for'] = data

        await MessageManager.update_menu(
            query, context,
            INPUT_NEW_PHOTO_MESSAGE,
            get_input_back_keyboard('back_to_personal_data')
        )

    elif data == 'preview_edit_additional':
        context.user_data['waiting_for'] = 'preview_edit_additional'
        data_name = context.user_data.get('additional_data_name', 'Дополнительная информация')

        await MessageManager.update_menu(
            query, context,
            INPUT_NEW_ADDITIONAL_DATA_MESSAGE.format(data_name=data_name),
            get_input_back_keyboard('back_to_personal_data')
        )

    return ConversationHandler.WAITING


async def process_preview_edit_text(update, context, text, action):
    if action == 'preview_edit_description':
        context.user_data['description'] = text

    elif action == 'preview_edit_additional':
        context.user_data['additional_data_value'] = text

    return await show_ticket_preview_text(update, context)
