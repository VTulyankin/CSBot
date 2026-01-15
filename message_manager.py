import logging
from telegram.ext import ContextTypes
from telegram import Update, InputMediaPhoto
import time

logger = logging.getLogger(__name__)


class MessageManager:
    @staticmethod
    def update_menu_timestamp(context: ContextTypes.DEFAULT_TYPE):
        context.user_data['menu_updated_at'] = time.time()

    @staticmethod
    def should_create_new_menu(context: ContextTypes.DEFAULT_TYPE) -> bool:
        last_update = context.user_data.get('menu_updated_at', 0)
        return (time.time() - last_update) > 600

    @staticmethod
    async def delete_notification(context: ContextTypes.DEFAULT_TYPE, chat_id: int):
        notif_id = context.user_data.get('notification_message_id')
        if notif_id:
            try:
                await context.bot.delete_message(chat_id=chat_id, message_id=notif_id)
            except:
                pass
            context.user_data.pop('notification_message_id', None)

    @staticmethod
    async def delete_menu(context: ContextTypes.DEFAULT_TYPE, chat_id: int):
        menu_id = context.user_data.get('menu_message_id')
        if menu_id:
            try:
                await context.bot.delete_message(chat_id=chat_id, message_id=menu_id)
            except:
                pass
        context.user_data.pop('menu_message_id', None)
        context.user_data.pop('menu_has_photo', None)

    @staticmethod
    async def update_menu(query, context: ContextTypes.DEFAULT_TYPE, text: str, keyboard,
                          has_photo: bool = False, photo_id: str = None):
        chat_id = query.message.chat_id
        notification_sent = context.user_data.get('notification_message_id') is not None
        await MessageManager.delete_notification(context, chat_id)

        should_recreate = MessageManager.should_create_new_menu(context)
        last_has_photo = context.user_data.get('menu_has_photo', False)
        media_changed = last_has_photo != has_photo

        if should_recreate or notification_sent or media_changed:
            await MessageManager.delete_menu(context, chat_id)

            if has_photo and photo_id:
                msg = await context.bot.send_photo(
                    chat_id=chat_id,
                    photo=photo_id,
                    caption=text,
                    reply_markup=keyboard
                )
            else:
                msg = await context.bot.send_message(
                    chat_id=chat_id,
                    text=text,
                    reply_markup=keyboard
                )

            context.user_data['menu_message_id'] = msg.message_id
            context.user_data['menu_has_photo'] = has_photo
            MessageManager.update_menu_timestamp(context)
        else:
            try:
                if has_photo:
                    await query.message.edit_caption(caption=text, reply_markup=keyboard)
                else:
                    await query.edit_message_text(text=text, reply_markup=keyboard)

                MessageManager.update_menu_timestamp(context)
                context.user_data['menu_has_photo'] = has_photo
            except Exception as e:
                logger.warning(f"Не удалось отредактировать сообщение: {e}")
                await MessageManager.delete_menu(context, chat_id)

                if has_photo and photo_id:
                    msg = await context.bot.send_photo(
                        chat_id=chat_id,
                        photo=photo_id,
                        caption=text,
                        reply_markup=keyboard
                    )
                else:
                    msg = await context.bot.send_message(
                        chat_id=chat_id,
                        text=text,
                        reply_markup=keyboard
                    )

                context.user_data['menu_message_id'] = msg.message_id
                context.user_data['menu_has_photo'] = has_photo
                MessageManager.update_menu_timestamp(context)

    @staticmethod
    async def send_notification(context: ContextTypes.DEFAULT_TYPE, user_id: int, text: str, keyboard):
        await MessageManager.delete_notification(context, user_id)

        msg = await context.bot.send_message(
            chat_id=user_id,
            text=text,
            reply_markup=keyboard
        )

        context.user_data['notification_message_id'] = msg.message_id

    @staticmethod
    async def send_confirmation(context: ContextTypes.DEFAULT_TYPE, chat_id: int, text: str, keyboard):
        await MessageManager.delete_notification(context, chat_id)

        msg = await context.bot.send_message(
            chat_id=chat_id,
            text=text,
            reply_markup=keyboard
        )

        context.user_data['notification_message_id'] = msg.message_id

    @staticmethod
    async def update_menu_text(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str, keyboard):
        chat_id = update.effective_chat.id
        menu_id = context.user_data.get('menu_message_id')

        notification_sent = context.user_data.get('notification_message_id') is not None
        await MessageManager.delete_notification(context, chat_id)

        should_recreate = MessageManager.should_create_new_menu(context)
        last_has_photo = context.user_data.get('menu_has_photo', False)

        if should_recreate or notification_sent or not menu_id or last_has_photo:
            await MessageManager.delete_menu(context, chat_id)

            msg = await context.bot.send_message(
                chat_id=chat_id,
                text=text,
                reply_markup=keyboard
            )

            context.user_data['menu_message_id'] = msg.message_id
            context.user_data['menu_has_photo'] = False
            MessageManager.update_menu_timestamp(context)
        else:
            try:
                await context.bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=menu_id,
                    text=text,
                    reply_markup=keyboard
                )

                MessageManager.update_menu_timestamp(context)
            except:
                await MessageManager.delete_menu(context, chat_id)

                msg = await context.bot.send_message(
                    chat_id=chat_id,
                    text=text,
                    reply_markup=keyboard
                )

                context.user_data['menu_message_id'] = msg.message_id
                context.user_data['menu_has_photo'] = False
                MessageManager.update_menu_timestamp(context)
