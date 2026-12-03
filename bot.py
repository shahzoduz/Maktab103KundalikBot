import os
import logging

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes
)

# Log sozlamalari
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

SCHOOL_NAME = "103-maktab"


# Asosiy menyu
def main_menu():
    keyboard = [
        [
            InlineKeyboardButton("👨‍🎓 O‘quvchi", callback_data="student"),
            InlineKeyboardButton("👨‍👩‍👧 Ota-ona", callback_data="parent")
        ],
        [
            InlineKeyboardButton("📚 Baholar", callback_data="grades"),
            InlineKeyboardButton("📅 Davomat", callback_data="attendance")
        ],
        [
            InlineKeyboardButton("📝 Uy vazifalari", callback_data="homework"),
            InlineKeyboardButton("🕒 Dars jadvali", callback_data="schedule")
        ],
        [
            InlineKeyboardButton("ℹ️ Yordam", callback_data="help")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)


# /start komandasi
async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    text = (
        f"Assalomu alaykum!\n\n"
        f"🏫 {SCHOOL_NAME} Kundalik botiga xush kelibsiz!\n\n"
        "Kerakli bo‘limni tanlang:"
    )

    await update.message.reply_text(
        text,
        reply_markup=main_menu()
    )


# Tugmalarni boshqarish
async def button_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    query = update.callback_query
    await query.answer()

    sections = {
        "student": (
            "👨‍🎓 O‘quvchi bo‘limi\n\n"
            "O‘quvchi akkauntini ulash xizmati "
            "rasmiy integratsiya tayyorlangach ishga tushadi."
        ),
        "parent": (
            "👨‍👩‍👧 Ota-ona bo‘limi\n\n"
            "Ota-ona akkauntini ulash xizmati "
            "rasmiy integratsiya tayyorlangach ishga tushadi."
        ),
        "grades": (
            "📚 Baholar\n\n"
            "Baholarni ko‘rish uchun Kundalik bilan "
            "rasmiy xavfsiz integratsiya talab qilinadi."
        ),
        "attendance": (
            "📅 Davomat\n\n"
            "Davomat ma’lumotlari integratsiya "
            "ulangandan keyin ko‘rsatiladi."
        ),
        "homework": (
            "📝 Uy vazifalari\n\n"
            "Uy vazifalarini ko‘rish xizmati "
            "integratsiyadan keyin ishga tushadi."
        ),
        "schedule": (
            "🕒 Dars jadvali\n\n"
            "Dars jadvali ma’lumotlari hali ulanmagan."
        ),
        "help": (
            "ℹ️ Yordam\n\n"
            "Bot bo‘yicha yordam uchun maktab "
            "ma’muriyatiga murojaat qiling."
        )
    }

    text = sections.get(
        query.data,
        "Bo‘lim topilmadi."
    )

    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton(
                "⬅️ Bosh menyu",
                callback_data="home"
            )]
        ])
    )

    if query.data == "home":
        await query.edit_message_text(
            f"🏫 {SCHOOL_NAME}\n\nKerakli bo‘limni tanlang:",
            reply_markup=main_menu()
        )


# Bot xatolarini qayd qilish
async def error_handler(
    update: object,
    context: ContextTypes.DEFAULT_TYPE
):
    logging.error("Botda xatolik yuz berdi: %s", context.error)


# Botni ishga tushirish
def main():
    if not BOT_TOKEN:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN sozlanmagan!"
        )

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        CallbackQueryHandler(button_handler)
    )
    app.add_error_handler(error_handler)

    print("103-maktab Telegram boti ishga tushdi!")

    app.run_polling()


if __name__ == "__main__":
    main()
