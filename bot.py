import logging
import os
import sqlite3
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

load_dotenv()

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
log = logging.getLogger("103-library")

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
SCHOOL_NAME = os.getenv("SCHOOL_NAME", "103-maktab").strip()
DB_PATH = Path(os.getenv("DATABASE_PATH", "data/library.sqlite3"))
FORTY_CHARS = 42


def parse_ids(value: str) -> set[int]:
    ids: set[int] = set()
    for item in value.split(","):
        item = item.strip()
        if item.isdigit():
            ids.add(int(item))
    return ids


ADMIN_IDS = parse_ids(os.getenv("ADMIN_IDS", ""))
LIBRARIAN_IDS = parse_ids(os.getenv("LIBRARIAN_IDS", ""))
STAFF_IDS = ADMIN_IDS | LIBRARIAN_IDS

CATEGORIES = {
    "textbooks": "📘 Darsliklar",
    "fiction": "📚 Badiiy adabiyot",
    "children": "🧸 Bolalar adabiyoti",
    "method": "📝 Metodik qo‘llanmalar",
    "other": "📖 Boshqa kitoblar",
}


def db_connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db() -> None:
    with db_connect() as con:
        con.execute(
            """CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL DEFAULT '',
                category TEXT NOT NULL,
                grade TEXT NOT NULL DEFAULT '',
                file_id TEXT NOT NULL,
                file_name TEXT NOT NULL DEFAULT '',
                added_by INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        con.execute(
            """CREATE TABLE IF NOT EXISTS downloads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                downloaded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
        )


def main_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📘 Darsliklar", callback_data="cat:textbooks"),
            InlineKeyboardButton("📚 Badiiy adabiyot", callback_data="cat:fiction"),
        ],
        [
            InlineKeyboardButton("🧸 Bolalar adabiyoti", callback_data="cat:children"),
            InlineKeyboardButton("📝 Metodik qo‘llanmalar", callback_data="cat:method"),
        ],
        [InlineKeyboardButton("📖 Boshqa kitoblar", callback_data="cat:other")],
        [
            InlineKeyboardButton("🔎 Kitob qidirish", callback_data="search_help"),
            InlineKeyboardButton("ℹ️ Yordam", callback_data="help"),
        ],
    ])


def staff_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("➕ PDF kitob qo‘shish", callback_data="add_help")],
        [InlineKeyboardButton("📊 Kutubxona statistikasi", callback_data="stats")],
        [InlineKeyboardButton("🆔 Mening Telegram ID", callback_data="myid")],
    ])


def home_text() -> str:
    return (
        f"🏫 {SCHOOL_NAME.upper()} ELEKTRON KUTUBXONASI\n\n"
        "Bilim sari bir qadam!\n\n"
        "Kerakli bo‘limni tanlang. Kitoblar PDF shaklida taqdim etiladi."
    )


def is_staff(user_id: int) -> bool:
    return user_id in STAFF_IDS


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    name = user.first_name if user else "foydalanuvchi"
    await update.effective_message.reply_text(
        f"Assalomu alaykum, {name}!\n\n{home_text()}",
        reply_markup=main_keyboard(),
    )
    if user and is_staff(user.id):
        await update.effective_message.reply_text(
            "🔐 Xodimlar boshqaruv paneli:", reply_markup=staff_keyboard()
        )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        "📚 KUTUBXONADAN FOYDALANISH\n\n"
        "• Menyudan kitob bo‘limini tanlang.\n"
        "• Kitob nomi yoki muallifi bo‘yicha qidiring: /search kitob nomi\n"
        "• Telegram ID raqamingizni bilish: /myid\n"
        "• Xodimlar PDF qo‘shish uchun /addbook buyrug‘idan foydalanadi.\n"
        "• Jarayonni bekor qilish: /cancel",
        reply_markup=main_keyboard(),
    )


async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        f"Telegram ID raqamingiz: {update.effective_user.id}"
    )


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data.pop("awaiting_book_pdf", None)
    context.user_data.pop("awaiting_search_query", None)
    await update.effective_message.reply_text(
        "Amal bekor qilindi.", reply_markup=main_keyboard()
    )


async def addbook_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not user or not is_staff(user.id):
        await update.effective_message.reply_text(
            "⛔ PDF kitob qo‘shish faqat administrator va kutubxonachiga ruxsat etilgan."
        )
        return
    context.user_data["awaiting_book_pdf"] = True
    await update.effective_message.reply_text(
        "📥 Endi PDF kitobni hujjat (Document) sifatida yuboring.\n\n"
        "PDF izohiga (caption) quyidagi ma’lumotlarni yozing:\n\n"
        "Nomi: O‘zbekiston tarixi\n"
        "Muallif: Muallif nomi\n"
        "Bo‘lim: textbooks\n"
        "Sinf: 7-sinf\n\n"
        "Bo‘lim kodlari: textbooks, fiction, children, method, other.\n"
        "Bekor qilish uchun /cancel yuboring."
    )


def parse_caption(caption: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in (caption or "").splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip().lower()] = value.strip()
    title = fields.get("nomi") or fields.get("title") or ""
    author = fields.get("muallif") or fields.get("author") or ""
    category = (
        fields.get("bo‘lim")
        or fields.get("bo'lim")
        or fields.get("bolim")
        or fields.get("category")
        or "other"
    ).strip().lower()
    grade = fields.get("sinf") or fields.get("grade") or ""
    return {"title": title, "author": author, "category": category, "grade": grade}


async def receive_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    message = update.effective_message
    doc = message.document if message else None
    if not doc:
        return
    if not user or not is_staff(user.id) or not context.user_data.get("awaiting_book_pdf"):
        await message.reply_text(
            "PDF qo‘shish uchun ruxsatli xodim /addbook buyrug‘ini yuborishi kerak."
        )
        return
    file_name = doc.file_name or ""
    if doc.mime_type != "application/pdf" and not file_name.lower().endswith(".pdf"):
        await message.reply_text("❗ Faqat PDF fayl yuboring.")
        return
    if doc.file_size and doc.file_size > 50 * 1024 * 1024:
        await message.reply_text("❗ Fayl 50 MB dan katta. Kichikroq PDF yuboring.")
        return

    info = parse_caption(message.caption or "")
    if not info["title"]:
        await message.reply_text(
            "Kitob nomi kiritilmagan. Izohda Nomi: ... deb yozib qayta yuboring."
        )
        return
    if info["category"] not in CATEGORIES:
        await message.reply_text(
            "Bo‘lim kodi noto‘g‘ri. Quyidagilardan foydalaning: " + ", ".join(CATEGORIES)
        )
        return

    with db_connect() as con:
        cur = con.execute(
            "INSERT INTO books(title, author, category, grade, file_id, file_name, added_by) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                info["title"],
                info["author"],
                info["category"],
                info["grade"],
                doc.file_id,
                file_name,
                user.id,
            ),
        )
        book_id = cur.lastrowid
    context.user_data["awaiting_book_pdf"] = False
    await message.reply_text(
        f"✅ Kitob kutubxonaga qo‘shildi!\nRaqami: {book_id}\nNomi: {info['title']}",
        reply_markup=main_keyboard(),
    )


async def show_category(query: Any, category: str) -> None:
    label = CATEGORIES.get(category)
    if not label:
        await query.edit_message_text("Bo‘lim topilmadi.", reply_markup=main_keyboard())
        return
    with db_connect() as con:
        rows = con.execute(
            "SELECT id, title, author, grade FROM books WHERE category=? ORDER BY title LIMIT 40",
            (category,),
        ).fetchall()
    if not rows:
        await query.edit_message_text(
            f"{label}\n\nHozircha bu bo‘limga kitob joylanmagan.",
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("⬅️ Bosh menyu", callback_data="home")]]
            ),
        )
        return
    buttons = []
    for row in rows:
        title = row["title"][:FORTY_CHARS]
        suffix = f" ({row['grade']})" if row["grade"] else ""
        buttons.append(
            [InlineKeyboardButton("📄 " + title + suffix, callback_data=f"book:{row['id']}")]
        )
    buttons.append([InlineKeyboardButton("⬅️ Bosh menyu", callback_data="home")])
    await query.edit_message_text(
        f"{label}\n\nKitobni tanlang:", reply_markup=InlineKeyboardMarkup(buttons)
    )


async def send_book(query: Any, book_id: int) -> None:
    with db_connect() as con:
        row = con.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
    if not row:
        await query.message.reply_text("Kitob topilmadi.")
        return
    caption = f"📚 {row['title']}"
    if row["author"]:
        caption += f"\n✍️ Muallif: {row['author']}"
    if row["grade"]:
        caption += f"\n🎓 Sinf: {row['grade']}"
    await query.message.reply_document(document=row["file_id"], caption=caption)
    with db_connect() as con:
        con.execute(
            "INSERT INTO downloads(book_id, user_id) VALUES (?, ?)",
            (book_id, query.from_user.id),
        )


async def run_search(message: Any, term: str) -> None:
    term = term.strip()
    if len(term) < 2:
        await message.reply_text("Kamida 2 ta harf kiriting. Masalan: /search tarix")
        return
    like = f"%{term}%"
    with db_connect() as con:
        rows = con.execute(
            "SELECT id, title, author, grade FROM books "
            "WHERE title LIKE ? OR author LIKE ? ORDER BY title LIMIT 25",
            (like, like),
        ).fetchall()
    if not rows:
        await message.reply_text("Bu so‘rov bo‘yicha kitob topilmadi.")
        return
    buttons = []
    for row in rows:
        title = row["title"][:FORTY_CHARS]
        if row["grade"]:
            title += f" ({row['grade']})"
        buttons.append(
            [InlineKeyboardButton("📄 " + title, callback_data=f"book:{row['id']}")]
        )
    await message.reply_text(
        "🔎 Qidiruv natijalari:", reply_markup=InlineKeyboardMarkup(buttons)
    )


async def search_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    term = " ".join(context.args).strip()
    await run_search(update.effective_message, term)


async def text_search_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if context.user_data.get("awaiting_search_query"):
        context.user_data["awaiting_search_query"] = False
        await run_search(update.effective_message, update.effective_message.text or "")


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not user or not is_staff(user.id):
        await update.effective_message.reply_text("⛔ Ruxsat yo‘q.")
        return
    with db_connect() as con:
        total = con.execute("SELECT COUNT(*) FROM books").fetchone()[0]
        downloads = con.execute("SELECT COUNT(*) FROM downloads").fetchone()[0]
        counts = con.execute(
            "SELECT category, COUNT(*) AS n FROM books GROUP BY category"
        ).fetchall()
    lines = [f"📊 Jami kitoblar: {total}", f"⬇️ Yuklab olishlar: {downloads}"]
    lines.extend(
        f"{CATEGORIES.get(row['category'], row['category'])}: {row['n']}" for row in counts
    )
    await update.effective_message.reply_text("\n".join(lines))


async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query:
        return
    await query.answer()
    data = query.data or ""
    if data == "home":
        await query.edit_message_text(home_text(), reply_markup=main_keyboard())
    elif data.startswith("cat:"):
        await show_category(query, data.split(":", 1)[1])
    elif data.startswith("book:"):
        try:
            await send_book(query, int(data.split(":", 1)[1]))
        except (ValueError, IndexError):
            await query.message.reply_text("Kitob raqami noto‘g‘ri.")
    elif data == "help":
        await query.message.reply_text(
            "Kitob bo‘limini tanlang yoki /search kitob nomi buyrug‘idan foydalaning.",
            reply_markup=main_keyboard(),
        )
    elif data == "search_help":
        context.user_data["awaiting_search_query"] = True
        await query.message.reply_text(
            "Qidirmoqchi bo‘lgan kitob nomi yoki muallifini yozing (yoki /search kitob nomi):"
        )
    elif data == "add_help":
        await addbook_help(update, context)
    elif data == "stats":
        await stats(update, context)
    elif data == "myid":
        await query.message.reply_text(f"Telegram ID raqamingiz: {query.from_user.id}")


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    log.exception("Botda xatolik yuz berdi", exc_info=context.error)


def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN topilmadi. .env.example faylidan .env yarating va tokenni kiriting."
        )
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(CommandHandler("addbook", addbook_help))
    app.add_handler(CommandHandler("search", search_command))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(MessageHandler(filters.Document.ALL, receive_document))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_search_handler))
    app.add_handler(CallbackQueryHandler(callback_handler))
    app.add_error_handler(error_handler)
    log.info("%s elektron kutubxonasi ishga tushdi", SCHOOL_NAME)
    app.run_polling()


if __name__ == "__main__":
    main()
