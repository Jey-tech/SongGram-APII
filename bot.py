import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters, CallbackContext
from config import BOT_TOKEN
from utils import add_song_to_db, get_user_playlist

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

def start(update: Update, context: CallbackContext):
    user_id = update.effective_user.id # گرفتن آیدی تلگرام کاربر
    
    # لینک مینی‌اپ همراه با آیدی کاربر (تا مینی‌اپ بدونه برای کیه)
    mini_app_url = f"https://jey-tech.github.io/SongGram-/?user_id={user_id}"
    
    keyboard = [
        [InlineKeyboardButton("🎵 Open SongGram", web_app={"url": mini_app_url})]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    update.message.reply_text(
        "🎵 Welcome to SongGram!\n\n"
        "Send me an MP3 to save it in your playlist, or open the Mini App to stream music!",
        reply_markup=reply_markup
    )

def handle_audio(update: Update, context: CallbackContext):
    chat_id = update.effective_chat.id
    message = update.message
    file_id, title = None, "Unknown Song"

    if message.audio:
        file_id, title = message.audio.file_id, message.audio.title or message.audio.file_name or title
    elif message.voice:
        file_id, title = message.voice.file_id, "Voice Message"
    elif message.document and message.document.mime_type and message.document.mime_type.startswith('audio/'):
        file_id, title = message.document.file_id, message.document.file_name or title
    else:
        return

    # ذخیره در دیتابیس
    add_song_to_db(chat_id, file_id, title)
    message.reply_text(f"✅ Song «{title}» added to your playlist!")

def main():
    # ⚠️ پورت پروکسی Hiddify اینجا تنظیم شده (12334)
    request_kwargs = {'proxy_url': 'http://127.0.0.1:12334', 'connect_timeout': 30, 'read_timeout': 30}
    
    updater = Updater(BOT_TOKEN, use_context=True, request_kwargs=request_kwargs)
    dp = updater.dispatcher

    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(MessageHandler(Filters.audio | Filters.voice | Filters.document, handle_audio))

    logger.info("Bot is running...")
    updater.start_polling()
    updater.idle()

if __name__ == '__main__':
    main()