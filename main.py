import os
import asyncio
import psycopg
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")
DATABASE_URL = os.environ.get("DATABASE_URL")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "0"))

SEND_DELAY = 0.08  # 每条消息间隔，人数多时更稳


def get_connection():
    return psycopg.connect(DATABASE_URL)


def init_db():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            chat_id BIGINT PRIMARY KEY
        )
    """)
    conn.commit()
    cur.close()
    conn.close()


def add_user(chat_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO users (chat_id) VALUES (%s) ON CONFLICT (chat_id) DO NOTHING",
        (chat_id,)
    )
    conn.commit()
    cur.close()
    conn.close()


def get_all_users():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT chat_id FROM users")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [row[0] for row in rows]


def get_user_count():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM users")
    count = cur.fetchone()[0]
    cur.close()
    conn.close()
    return count


def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    add_user(user_id)

    text = (
        "🎉 Welcome to NOVA55 Announcement Bot\n\n"
        "You will now receive:\n"
        "🔥 Free Credit Drops\n"
        "🔥 Limited Bonus Alerts\n"
        "🔥 VIP Promotions\n\n"
        "Stay tuned and good luck 🍀"
    )

    # 👉 按钮（改成你的 link）
    keyboard = [
        [
            InlineKeyboardButton("📢 Join Channel", url="https://t.me/nova55aus"),
            InlineKeyboardButton("👥 Join Group", url="https://t.me/nova55ausgroup"),
        ]
    ]

    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(text, reply_markup=reply_markup)


async def users_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("You are not allowed to use this command.")
        return

    total = get_user_count()
    await update.message.reply_text(f"Total users: {total}")


async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("You are not allowed to use this command.")
        return

    message = " ".join(context.args).strip()

    if not message:
        await update.message.reply_text("Usage:\n/broadcast your message here")
        return

    users = get_all_users()
    success = 0
    failed = 0

    await update.message.reply_text(
        f"Starting text broadcast...\nTotal users: {len(users)}"
    )

    for user_id in users:
        try:
            await context.bot.send_message(chat_id=user_id, text=message)
            success += 1
        except Exception as e:
            print(f"Failed to send text to {user_id}: {e}")
            failed += 1

        await asyncio.sleep(SEND_DELAY)

    await update.message.reply_text(
        f"Text broadcast completed.\n\nSuccess: {success}\nFailed: {failed}"
    )


async def broadcastphoto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("You are not allowed to use this command.")
        return

    photo = None
    caption = ""

    # 方法 1：Reply 一张图片，然后输入 /broadcastphoto 文案
    if update.message.reply_to_message and update.message.reply_to_message.photo:
        photo = update.message.reply_to_message.photo[-1].file_id
        caption = " ".join(context.args).strip()

    # 方法 2：/broadcastphoto 图片URL 文案
    elif len(context.args) >= 1:
        photo = context.args[0].strip()
        caption = " ".join(context.args[1:]).strip()

    else:
        await update.message.reply_text(
            "Usage:\n\n"
            "1. Reply to a photo with:\n"
            "/broadcastphoto caption here\n\n"
            "2. Or use image URL:\n"
            "/broadcastphoto IMAGE_URL caption here"
        )
        return

    users = get_all_users()
    success = 0
    failed = 0

    await update.message.reply_text(
        f"Starting photo broadcast...\nTotal users: {len(users)}"
    )

    for user_id in users:
        try:
            await context.bot.send_photo(
                chat_id=user_id,
                photo=photo,
                caption=caption if caption else None
            )
            success += 1
        except Exception as e:
            print(f"Failed to send photo to {user_id}: {e}")
            failed += 1

        await asyncio.sleep(SEND_DELAY)

    await update.message.reply_text(
        f"Photo broadcast completed.\n\nSuccess: {success}\nFailed: {failed}"
    )


def main():
    init_db()

    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("users", users_command))
    app.add_handler(CommandHandler("broadcast", broadcast))
    app.add_handler(CommandHandler("broadcastphoto", broadcastphoto))

    print("Bot running...")
    app.run_polling()


if __name__ == "__main__":
    main()
