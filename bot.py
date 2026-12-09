
import os
import logging

from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

# -----------------------------
# تنظیمات اولیه
# -----------------------------

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

logger = logging.getLogger(__name__)


# -----------------------------
# منوی اصلی ربات
# -----------------------------

MAIN_MENU = [
    ["🚨 تحلیل Tripod Beta", "📋 تحلیل SCAT"],
    ["🔍 تحلیل RCA و 5Why", "🎯 تحلیل Bow-Tie"],
    ["⚠️ ارزیابی ریسک", "📊 گزارش مدیریتی"],
    ["ℹ️ راهنما"]
]


async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    context.user_data["inputs"] = []

    keyboard = ReplyKeyboardMarkup(
        MAIN_MENU,
        resize_keyboard=True
    )

    await update.message.reply_text(
        "سلام! 👋\n\n"
        "به سامانه هوشمند تحلیل حوادث و ریسک HSE خوش آمدید.\n\n"
        "لطفاً یکی از روش‌های زیر را انتخاب کنید.",
        reply_markup=keyboard
    )


# -----------------------------
# راهنما
# -----------------------------

async def help_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    await update.message.reply_text(
        "📚 راهنمای HSE Smart Analyst\n\n"
        "/start - منوی اصلی\n"
        "/help - راهنما\n"
        "/ping - تست اتصال\n"
        "/cancel - پاک کردن اطلاعات موقت\n\n"
        "روش‌های قابل انتخاب:\n"
        "1. Tripod Beta\n"
        "2. SCAT\n"
        "3. RCA و 5Why\n"
        "4. Bow-Tie\n"
        "5. ارزیابی ریسک"
    )


# -----------------------------
# تست اتصال
# -----------------------------

async def ping(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    await update.message.reply_text(
        "✅ ربات HSE Smart Analyst فعال است."
    )


# -----------------------------
# پاک کردن اطلاعات موقت
# -----------------------------

async def cancel(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    context.user_data["inputs"] = []
    context.user_data.pop("selected_method", None)

    await update.message.reply_text(
        "اطلاعات موقت پاک شد."
    )


# -----------------------------
# انتخاب روش تحلیل
# -----------------------------

METHODS = {
    "🚨 تحلیل Tripod Beta": "Tripod Beta",
    "📋 تحلیل SCAT": "SCAT",
    "🔍 تحلیل RCA و 5Why": "RCA-5Why",
    "🎯 تحلیل Bow-Tie": "Bow-Tie",
    "⚠️ ارزیابی ریسک": "Risk Assessment",
    "📊 گزارش مدیریتی": "Management Report"
}


async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    user_text = update.message.text.strip()

    if user_text == "ℹ️ راهنما":
        await help_command(update, context)
        return

    if user_text in METHODS:
        method = METHODS[user_text]

        context.user_data["selected_method"] = method
        context.user_data["inputs"] = []

        await update.message.reply_text(
            f"روش انتخابی شما: {method}\n\n"
            "لطفاً شرح حادثه، فعالیت یا اطلاعات موردنظر را ارسال کنید.\n\n"
            "برای لغو از /cancel استفاده کنید."
        )
        return

    selected_method = context.user_data.get("selected_method")

    if selected_method:
        context.user_data.setdefault("inputs", []).append(user_text)

        await update.message.reply_text(
            f"✅ اطلاعات دریافت شد.\n\n"
            f"روش تحلیل: {selected_method}\n"
            f"تعداد پیام‌های دریافت‌شده: "
            f"{len(context.user_data['inputs'])}\n\n"
            "می‌توانید اطلاعات بیشتری ارسال کنید یا از /cancel استفاده کنید.\n\n"
            "توجه: اطلاعات فعلاً فقط در حافظه موقت ربات نگهداری می‌شوند."
        )
    else:
        await update.message.reply_text(
            "لطفاً ابتدا یکی از روش‌های تحلیل را از منوی اصلی انتخاب کنید."
        )


# -----------------------------
# مدیریت خطا
# -----------------------------

async def error_handler(
    update: object,
    context: ContextTypes.DEFAULT_TYPE
):
    logger.error(
        "خطای پردازش پیام",
        exc_info=context.error
    )


# -----------------------------
# اجرای ربات
# -----------------------------

def main():

    if not TOKEN:
        raise RuntimeError(
            "Secret با نام TELEGRAM_BOT_TOKEN تنظیم نشده است."
        )

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("ping", ping))
    app.add_handler(CommandHandler("cancel", cancel))

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_message
        )
    )

    app.add_error_handler(error_handler)

    logger.info("HSE Smart Analyst started successfully.")

    app.run_polling()


if __name__ == "__main__":
    main()
