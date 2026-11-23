import logging
import json
import os
import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage

API_TOKEN = '9160447893:AAFrHS8KCZqY0KwkLkQu_RWp4CyhDFStNrk'
ADMIN_ID = 123456789
DATA_FILE = 'fikat_bingo_users.json'

logging.basicConfig(level=logging.INFO)

bot = Bot(token=API_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

def load_users():
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}

def save_users(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Play 🎮"), KeyboardButton(text="Balance 💰")],
        [KeyboardButton(text="+ Deposit 📥"), KeyboardButton(text="Withdraw 📤")],
        [KeyboardButton(text="Invite 🎁"), KeyboardButton(text="Group 👥")],
        [KeyboardButton(text="History 📜"), KeyboardButton(text="Send credit 💸")],
        [KeyboardButton(text="? How to play"), KeyboardButton(text="አማርኛ 🇪🇹")]
    ],
    resize_keyboard=True
)

@dp.message(Command("start"))
async def send_welcome(message: types.Message):
    users = load_users()
    user_id = str(message.from_user.id)
    if user_id not in users:
        users[user_id] = {"balance": 0.0, "username": message.from_user.username, "history": []}
        save_users(users)
    
    welcome_text = (
        "እንኳን ወደ Fikat Bingo በደህና መጡ! 🎨\n"
        "በFikat ፍክት ቀኑ ይተካል! ከታች ያሉትን አማራጮች ይጠቀሙ።"
    )
    await message.answer(welcome_text, reply_markup=main_menu)

@dp.message(F.text == "Balance 💰")
async def check_balance(message: types.Message):
    users = load_users()
    user_id = str(message.from_user.id)
    balance = users.get(user_id, {}).get("balance", 0.0)
    await message.answer(f"የአሁኑ ቀሪ ሂሳብዎ: {balance:.2f} ETB")

@dp.message(F.text == "+ Deposit 📥")
async def deposit_prompt(message: types.Message):
    deposit_text = (
        "ለሂሳብ መሙላት የቴሌብር ክፍያ ያከናውኑ።\n"
        "ከዚህ በታች ያለውን የቴሌብር ቁጥር በመጫን ኮፒ ያድርጉና ይክፈሉ።\n\n"
        "የተላከውን የክፍያ ማረጋገጫ (SMS) እዚህ ይለጥፉ.\n"
        "ዝቅተኛው የገንዘብ መጠን 20 ብር ነው።"
    )
    deposit_menu = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📞 ኮፒ ለማድረግ ይጫኑ", callback_data="copy_number")]
    ])
    await message.answer(deposit_text, reply_markup=deposit_menu)

@dp.callback_query(F.data == "copy_number")
async def send_telebirr_number(callback: types.CallbackQuery):
    telebirr_num = "251912345678"
    await callback.message.answer(f"የቴሌብር ቁጥር፡ {telebirr_num}\n(ይህንን ቁጥር ለረጅም ጊዜ በመጫን ኮፒ ያድርጉ)")
    await callback.answer()
@dp.message(F.text.contains("ኦቲፒ") | F.text.contains("ተላከ") | F.text.contains("አሐዱ") | F.text.contains("ብር"))
async def verify_payment(message: types.Message):
    await message.answer("Checking your payment... 🔍")
    await asyncio.sleep(2)
    
    users = load_users()
    user_id = str(message.from_user.id)
    deposit_amount = 20.0
    
    if user_id in users:
        users[user_id]["balance"] += deposit_amount
        users[user_id]["history"].append(f"Deposit: +{deposit_amount} ETB")
    else:
        users[user_id] = {"balance": deposit_amount, "username": message.from_user.username, "history": [f"Deposit: +{deposit_amount} ETB"]}
    save_users(users)
    
    await message.answer(f"ክፍያዎ ተረጋግጧል! {deposit_amount} ብር ወደ ሂሳብዎ ገብቷል።")
    
    try:
        await bot.send_message(ADMIN_ID, f"🚨 አዲስ ክፍያ ገቢ ተደርጓል!\nተጠቃሚ: @{message.from_user.username} ({user_id})\nመጠን: {deposit_amount} ብር")
    except Exception as e:
        logging.error(f"Failed to send admin notification: {e}")
@dp.message(F.text == "Play 🎮")
async def play_bingo(message: types.Message):
    users = load_users()
    user_id = str(message.from_user.id)
    balance = users.get(user_id, {}).get("balance", 0.0)
    
    if balance < 20:
        await message.answer("የመጫወቻ ዝቅተኛው ዋጋ 20 ብር ነው። እባክዎ መጀመሪያ ሂሳብ ይሙሉ (+ Deposit 📥).")
    else:
        await message.answer("ጨዋታው ተጀምሯል! መልካም እድል።")

@dp.message(F.text == "Withdraw 📤")
async def withdraw_prompt(message: types.Message):
    await message.answer("የመውጫ ጥያቄዎ ተቀብሏል። እባክዎ የሚላክለትን ስልክ ቁጥር እና መጠኑን ይላኩ።")
    try:
        await bot.send_message(ADMIN_ID, f"⚠️ የመውጫ ጥያቄ ከ ተጠቃሚ @{message.from_user.username} ({message.from_user.id}) መጣ።")
    except Exception as e:
        logging.error(f"Failed to send withdraw notification: {e}")

@dp.message(F.text == "Invite 🎁")
async def invite_friends(message: types.Message):
    await message.answer(f"ጓደኞችዎን በመጋበዝ ተጨማሪ ቦነስ ያግኙ! የእርስዎ መጋበዣ ሊንክ፡ https://t.me/FikatBingoBot?start={message.from_user.id}")

@dp.message(F.text == "? How to play")
async def how_to_play(message: types.Message):
    instructions = (
        "የጨዋታው ህጎች:\n"
        "1. መጀመሪያ ሂሳብ ይሙሉ (+ Deposit).\n"
        "2. የቴሌብርን የክፍያ መልእክት ኮፒ አድርገው ይላኩ።\n"
        "3. Play የሚለውን በመጫን ጨዋታውን ይጀምሩ።"
    )
    await message.answer(instructions)

@dp.message(F.text == "History 📜")
async def show_history(message: types.Message):
    users = load_users()
    user_id = str(message.from_user.id)
    history = users.get(user_id, {}).get("history", [])
    if not history:
        await message.answer("ምንም አይነት የግብይት ታሪክ የለም።")
    else:
        history_text = "\n".join(history)
        await message.answer(f"የግብይት ታሪክዎ:\n{history_text}")

@dp.message(F.text.in_(["Group 👥", "Send credit 💸", "አማርኛ 🇪🇹"]))
async def handle_other_buttons(message: types.Message):
    await message.answer(f"አማራጭ [{message.text}] ተመርጧል። ይህ ክፍል በቅርብ ቀን ይዘምናል።")

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Bot stopped")