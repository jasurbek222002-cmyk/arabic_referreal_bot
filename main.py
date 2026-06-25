import asyncio
import os
import sqlite3

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command, CommandObject
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise ValueError("BOT_TOKEN topilmadi!")

BOT_USERNAME = "jasur_arabic_bot"
CHANNEL_USERNAME = "@jasur_arabic"
COURSE_LINK = "https://t.me/+bGOQ2K-V5ak4ZDdi"

bot = Bot(token=TOKEN)
dp = Dispatcher()

conn = sqlite3.connect("bot.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    referrer_id INTEGER,
    referrals INTEGER DEFAULT 0,
    verified INTEGER DEFAULT 0
)
""")
conn.commit()


# ================= START =================
@dp.message(Command("start"))
async def start_handler(message: types.Message, command: CommandObject):

    user_id = message.from_user.id

    cursor.execute("SELECT user_id FROM users WHERE user_id=?", (user_id,))
    exists = cursor.fetchone()

    if not exists:

        referrer_id = None

        if command.args:
            try:
                referrer_id = int(command.args)
                if referrer_id == user_id:
                    referrer_id = None
            except:
                referrer_id = None

        cursor.execute(
            "INSERT INTO users (user_id, referrer_id) VALUES (?, ?)",
            (user_id, referrer_id)
        )
        conn.commit()

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📢 Kanalga o'tish", url="https://t.me/jasur_arabic")],
            [InlineKeyboardButton(text="✅ Tekshirish", callback_data="check_sub")]
        ]
    )

    await message.answer(
        "👋 Assalomu alaykum!\n\n"
        "Kursga kirish uchun avval kanalga obuna bo'ling:\n"
        "https://t.me/jasur_arabic",
        reply_markup=keyboard
    )


# ================= CHECK SUB =================
@dp.callback_query(lambda c: c.data == "check_sub")
async def check_subscription(callback: CallbackQuery):

    user_id = callback.from_user.id

    try:
        member = await bot.get_chat_member(CHANNEL_USERNAME, user_id)

        if member.status not in ["member", "administrator", "creator"]:
            await callback.message.answer("❌ Avval kanalga obuna bo'ling.")
            await callback.answer()
            return

        cursor.execute(
            "SELECT referrer_id, verified FROM users WHERE user_id=?",
            (user_id,)
        )
        row = cursor.fetchone()

        if not row:
            await callback.answer()
            return

        referrer_id, verified = row

        # faqat 1 marta hisoblash
        if verified == 0:

            cursor.execute(
                "UPDATE users SET verified=1 WHERE user_id=?",
                (user_id,)
            )

            # referral qo'shish
            if referrer_id:

                cursor.execute(
                    "UPDATE users SET referrals = referrals + 1 WHERE user_id=?",
                    (referrer_id,)
                )

                # 10 ga yetganini tekshirish
                cursor.execute(
                    "SELECT referrals FROM users WHERE user_id=?",
                    (referrer_id,)
                )

                data = cursor.fetchone()

                if data and data[0] == 10:
                    try:
                        await bot.send_message(
                            referrer_id,
                            "🎉 Tabriklaymiz!\n\n"
                            "Siz 10 ta referral yig'dingiz!\n\n"
                            f"Kurs guruhi:\n{COURSE_LINK}"
                        )
                    except:
                        pass

            conn.commit()

        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="📤 Referral link", callback_data="get_ref")],
                [InlineKeyboardButton(text="📊 Mening natijam", callback_data="my_stats")]
            ]
        )

        await callback.message.answer("✅ Obuna tasdiqlandi!", reply_markup=keyboard)
        await callback.answer()

    except Exception as e:
        await callback.message.answer(f"Xatolik: {e}")
        await callback.answer()


# ================= REF LINK =================
@dp.callback_query(lambda c: c.data == "get_ref")
async def get_ref(callback: CallbackQuery):

    user_id = callback.from_user.id

    link = f"https://t.me/{BOT_USERNAME}?start={user_id}"

    await callback.message.answer(
        "🔗 Sizning referral linkingiz:\n\n"
        f"{link}\n\n"
        "10 ta odam kirsa kurs ochiladi."
    )

    await callback.answer()


# ================= STATS =================
@dp.callback_query(lambda c: c.data == "my_stats")
async def stats(callback: CallbackQuery):

    user_id = callback.from_user.id

    cursor.execute("SELECT referrals FROM users WHERE user_id=?", (user_id,))
    row = cursor.fetchone()

    if not row:
        await callback.message.answer("Ma'lumot topilmadi.")
        await callback.answer()
        return

    ref = row[0]

    if ref >= 10:
        text = f"🎉 Sizda {ref} ta referral bor!\n\nKurs: {COURSE_LINK}"
    else:
        text = f"📊 Sizda {ref} ta referral bor.\nYana {10 - ref} ta kerak."

    await callback.message.answer(text)
    await callback.answer()


# ================= RUN =================
async def main():
    print("Bot ishga tushdi...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())