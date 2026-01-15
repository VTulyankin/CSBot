from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
from admin.handlers_admin import is_admin_check, admin_start
from user.handlers_user import start as user_start, menu as user_menu


async def dispatch_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if is_admin_check(user_id):
        return await admin_start(update, context)
    else:
        return await user_start(update, context)


async def dispatch_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if is_admin_check(user_id):
        return await admin_start(update, context)
    else:
        return await user_menu(update, context)


async def dispatch_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    from admin.handlers_admin import admin_callback
    from user.handlers_user import handle_callback as user_handle_callback

    user_id = update.effective_user.id

    if is_admin_check(user_id):
        return await admin_callback(update, context)
    else:
        return await user_handle_callback(update, context)
