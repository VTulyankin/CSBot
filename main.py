import logging

from telegram import Update

from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ConversationHandler,
    ChatMemberHandler,
    PicklePersistence
)

from handlers import dispatch_start, dispatch_callback, dispatch_menu
from admin.handlers_admin import handle_group_callback, handle_chat_member_update, \
    initialize_admin_cache
from user.handlers_user import handle_text_input, handle_photo_input
from tokens import TOKEN

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

logger = logging.getLogger(__name__)


async def post_init(application: Application):
    await initialize_admin_cache(application)


def main():
    persistence = PicklePersistence(filepath='bot_persistence.pkl')
    application = Application.builder().token(TOKEN).persistence(persistence).post_init(post_init).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler('start', dispatch_start)],
        states={
            ConversationHandler.WAITING: [
                CallbackQueryHandler(dispatch_callback),
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_input),
                MessageHandler(filters.PHOTO, handle_photo_input),
            ],
        },
        fallbacks=[
            CommandHandler('start', dispatch_start),
            CommandHandler('menu', dispatch_menu)
        ],
        allow_reentry=True,
        per_chat=True,
        persistent=True,
        name='main_conversation'
    )

    application.add_handler(conv_handler)
    application.add_handler(CallbackQueryHandler(handle_group_callback))
    application.add_handler(ChatMemberHandler(handle_chat_member_update, ChatMemberHandler.MY_CHAT_MEMBER))

    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()
