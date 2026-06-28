import os
import sqlite3
from datetime import datetime

from telegram import Update, BotCommand
from telegram.ext import (
    Application,
    MessageHandler,
    CommandHandler,
    ContextTypes,
    filters
)

TOKEN = os.getenv("BOT_TOKEN")
KEYWORD = "#тренировка"

db = sqlite3.connect("training.db", check_same_thread=False)
cursor = db.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS trainings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    username TEXT,
    date TEXT
)
""")
db.commit()


async def check_training(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    text = update.message.text.lower()

    if KEYWORD in text:
        user = update.message.from_user

        username = user.username if user.username else user.first_name
        today = datetime.now().strftime("%Y-%m-%d")

        cursor.execute(
            """
            INSERT INTO trainings (user_id, username, date)
            VALUES (?, ?, ?)
            """,
            (user.id, username, today)
        )

        db.commit()

        await update.message.reply_text(
            f"✅ @{username}, тренировка засчитана!"
        )


async def statistics(update: Update, context: ContextTypes.DEFAULT_TYPE):
    month = datetime.now().strftime("%Y-%m")

    cursor.execute(
        """
        SELECT username, COUNT(*)
        FROM trainings
        WHERE date LIKE ?
        GROUP BY user_id
        ORDER BY COUNT(*) DESC
        """,
        (month + "%",)
    )

    rows = cursor.fetchall()

    if not rows:
        await update.message.reply_text(
            "📊 В этом месяце тренировок пока нет."
        )
        return

    message = "🏆 Рейтинг тренировок\n\n"

    for i, row in enumerate(rows, 1):
        message += f"{i}. @{row[0]} — {row[1]} тренировок\n"

    await update.message.reply_text(message)


async def my_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    month = datetime.now().strftime("%Y-%m")

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM trainings
        WHERE user_id=? AND date LIKE ?
        """,
        (user.id, month + "%")
    )

    count = cursor.fetchone()[0]

    await update.message.reply_text(
        f"🏋️ @{user.username}\n\n"
        f"Ваш результат за месяц: {count}"
    )


async def setup_menu(application):
    commands = [
        BotCommand("stats", "📊 Статистика"),
        BotCommand("my", "🏋️ Мои тренировки")
    ]

    await application.bot.set_my_commands(commands)


app = (
    Application.builder()
    .token(TOKEN)
    .post_init(setup_menu)
    .build()
)

app.add_handler(MessageHandler(filters.TEXT, check_training))
app.add_handler(CommandHandler("stats", statistics))
app.add_handler(CommandHandler("my", my_stats))

print("Bot started")

app.run_polling()
