from datetime import datetime, timedelta
import asyncio
import hashlib
import logging
import os
import re
import sqlite3

from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("fikat_bingo")

API_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "533712814"))
WEB_APP_URL = os.getenv("WEB_APP_URL", "https://fikat.app.aletcloud.com/").strip()

# Normalize webhook path so "/tg-webhook" and "tg-webhook" both work cleanly
raw_webhook_path = os.getenv("BOT_WEBHOOK_PATH", "/tg-webhook").strip()
WEBHOOK_PATH = "/" + raw_webhook_path.lstrip("/")

# Allow explicit BOT_WEBHOOK_URL; otherwise build from WEB_APP_URL + WEBHOOK_PATH
base_url = WEB_APP_URL.rstrip("/")
if base_url.endswith(WEBHOOK_PATH):
    WEBHOOK_URL = os.getenv("BOT_WEBHOOK_URL", base_url).strip()
else:
    WEBHOOK_URL = os.getenv("BOT_WEBHOOK_URL", f"{base_url}{WEBHOOK_PATH}").strip()

DB_NAME = os.getenv("DB_PATH", "bot_database.db")
TELEBIRR_NUMBER = "0932596607"
CBE_ACCOUNT = "1000278191811"
EXPIRY_MINUTES = 10
MIN_DEPOSIT = 20.0
MIN_WITHDRAWAL = 50.0

WELCOME_TEXT = (
    "እንኳን ወደ Fikat Bingo በደህና መጡ ጨዋታውን ለመጀመር ከታች play የሚለውን ይጫኑ"
)

bot = Bot(token=API_TOKEN) if API_TOKEN else None
dp = Dispatcher(storage=MemoryStorage())
app = FastAPI()

if os.path.isdir("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")


class PaymentPayload(BaseModel):
    user_id: int
    transaction_id: str
    amount: float
    phone_number: str
    timestamp: str


def get_connection():
    conn = sqlite3.connect(DB_NAME, timeout=15)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        username TEXT,
        points REAL DEFAULT 0.0,
        referrer INTEGER
    )
    """)

    cursor.execute("PRAGMA table_info(users)")
    columns = [col["name"] for col in cursor.fetchall()]
    if "referrer" not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN referrer INTEGER")

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS vip_cards (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        stake INTEGER NOT NULL DEFAULT 50,
        card_number INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        is_locked INTEGER NOT NULL DEFAULT 1,
        reserved_at TEXT NOT NULL,
        UNIQUE(stake, card_number)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        entry TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS used_sms (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sms_hash TEXT UNIQUE NOT NULL,
        tx_ref TEXT,
        user_id INTEGER NOT NULL,
        amount REAL NOT NULL,
        created_at TEXT NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS processed_api_tx (
        transaction_id TEXT PRIMARY KEY,
        user_id INTEGER NOT NULL,
        amount REAL NOT NULL,
        created_at TEXT NOT NULL
    )
    """)

    conn.commit()
    conn.close()


def add_history(user_id: int, entry: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO history (user_id, entry, created_at) VALUES (?, ?, ?)",
        (user_id, entry, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def upsert_user(
    user_id: int,
    username: str = "",
    default_points: float = 0.0,
    referrer: int | None = None,
):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO users (id, username, points, referrer)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            username = COALESCE(NULLIF(excluded.username, ''), users.username),
            referrer = COALESCE(users.referrer, excluded.referrer)
        """,
        (user_id, username or "", default_points, referrer),
    )
    conn.commit()
    conn.close()


def user_exists(user_id: int) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return row is not None


def get_user_balance(user_id: int) -> float:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT points FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return float(row["points"]) if row else 0.0


def update_user_balance(user_id: int, delta: float) -> bool:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT points FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return False

    new_balance = float(row["points"]) + delta
    if new_balance < 0:
        conn.close()
        return False

    cursor.execute(
        "UPDATE users SET points = ? WHERE id = ?", (new_balance, user_id)
    )
    conn.commit()
    conn.close()
    return True


def get_referrer(user_id: int) -> int | None:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT referrer FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return int(row["referrer"]) if row and row["referrer"] is not None else None


def get_locked_vip_cards(stake: int = 50) -> list[int]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT card_number FROM vip_cards
        WHERE stake = ? AND is_locked = 1
        ORDER BY card_number ASC
        """,
        (stake,),
    )
    rows = cursor.fetchall()
    conn.close()
    return [int(r["card_number"]) for r in rows]


def reserve_and_lock_vip_cards(
    user_id: int, card_numbers: list[int], stake: int = 50
) -> tuple[bool, str]:
    max_card = 1250 if stake >= 50 else 600
    if not card_numbers or len(card_numbers) > 2:
        return False, "ከ1 እስከ 2 ካርቴላ ብቻ መምረጥ ይችላሉ።"

    for num in card_numbers:
        if not isinstance(num, int) or num < 1 or num > max_card:
            return False, f"የካርቴላ ቁጥር ከ1 እስከ {max_card} መሆን አለበት።"

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT points FROM users WHERE id = ?", (user_id,))
        user_row = cursor.fetchone()
        if not user_row:
            return False, "የተጠቃሚ መረጃ አልተገኘም።"

        total_cost = len(card_numbers) * stake
        current_balance = float(user_row["points"])
        if current_balance < total_cost:
            return False, "በቂ ባላንስ የለዎትም።"

        placeholders = ",".join("?" for _ in card_numbers)
        cursor.execute(
            f"""
            SELECT card_number FROM vip_cards
            WHERE stake = ? AND is_locked = 1 AND card_number IN ({placeholders})
            """,
            (stake, *card_numbers),
        )
        taken = [int(r["card_number"]) for r in cursor.fetchall()]
        if taken:
            return False, f"እነዚህ ካርቴላዎች ቀድሞ ተይዘዋል/ተቆልፈዋል: {taken}"

        cursor.execute(
            "UPDATE users SET points = points - ? WHERE id = ?",
            (total_cost, user_id),
        )
        now_str = datetime.now().isoformat()
        for num in card_numbers:
            cursor.execute(
                """
                INSERT INTO vip_cards (stake, card_number, user_id, is_locked, reserved_at)
                VALUES (?, ?, ?, 1, ?)
                """,
                (stake, num, user_id, now_str),
            )

        cursor.execute(
            "INSERT INTO history (user_id, entry, created_at) VALUES (?, ?, ?)",
            (
                user_id,
                f"VIP {stake} ETB locked cards: {card_numbers} (-{total_cost:.2f} ETB)",
                now_str,
            ),
        )

        conn.commit()
        return True, "ካርቴላዎት በተሳካ ሁኔታ ተይዞ ተቆልፏል።"
    except Exception as e:
        conn.rollback()
        return False, f"ስህተት አጋጥሟል: {e}"
    finally:
        conn.close()


def reset_vip_round(stake: int = 50):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM vip_cards WHERE stake = ?", (stake,))
    conn.commit()
    conn.close()


def extract_amount_from_sms(text: str) -> float | None:
    patterns = [
        r"(?:ETB|Birr|ብር)\s*[:\-]?\s*([0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?)",
        r"([0-9]+(?:,[0-9]{3})(?:\.[0-9]+)?)\s(?:ETB|Birr|ብር)",
    ]
    for pat in patterns:
        match = re.search(pat, text, flags=re.IGNORECASE)
        if match:
            clean_num = match.group(1).replace(",", "")
            try:
                val = float(clean_num)
                if val > 0:
                    return val
            except ValueError:
                continue
    return None


def extract_tx_reference(text: str) -> str | None:
    patterns = [
        r"(?:transaction\s*(?:id|no|number)?|tx\s*(?:id|ref)?|ref(?:erence)?|ደረሰኝ\s*ቁጥር|መለያ|የሂሳብ\s*እንቅስቃሴ\s*ቁጥርዎ)\s*[:#\-]?\s*([A-Za-z0-9]{6,25})",
        r"transactioninfo\.ethiotelecom\.et/receipt/([A-Za-z0-9]{6,25})",
        r"\b([A-Z0-9]{8,20})\b",
    ]
    for pat in patterns:
        match = re.search(pat, text, flags=re.IGNORECASE)
        if match:
            token = match.group(1).upper()
            if token.lower() not in {"telebirr", "transaction", "received", "transferred"}:
                return token
    return None


def extract_sms_timestamp(text: str) -> datetime | None:
    patterns = [
        r"\b(\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}(?::\d{2})?)\b",
        r"\b(\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}(?::\d{2})?)\b",
    ]
    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M",
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y %H:%M",
    ]
    for pat in patterns:
        match = re.search(pat, text)
        if match:
            raw = match.group(1)
            for fmt in formats:
                try:
                    return datetime.strptime(raw, fmt)
                except ValueError:
                    continue
    return None


def is_valid_payment_sms(text: str) -> tuple[bool, str]:
    normalized = " ".join(text.strip().split())
    if len(normalized) < 20:
        return False, "short"

    lower = normalized.lower()
    fake_hints = ["fake", "test sms", "sample", "የውሸት", "ሙከራ"]
    if any(h in lower for h in fake_hints):
        return False, "fake"

    keywords = [
        "telebirr",
        "ቴሌብር",
        "cbe",
        "commercial bank",
        "transaction",
        "ደረሰኝ",
        "ተቀብለዋል",
        "ልከዋል",
        "ተላከ",
        "ብር",
        "etb",
        "birr",
    ]
    has_keyword = any(k in lower for k in keywords)
    has_amount = extract_amount_from_sms(normalized) is not None
    if not (has_keyword and has_amount):
        return False, "invalid"

    mentions_account = (
        TELEBIRR_NUMBER in normalized
        or CBE_ACCOUNT in normalized
        or "0932596607" in normalized
        or "1000278191811" in normalized
    )
    if not mentions_account:
        return False, "account_mismatch"

    tx_time = extract_sms_timestamp(normalized)
    if tx_time is None:
        return False, "missing_time"

    age = datetime.now() - tx_time
    if age < timedelta(seconds=0) or age > timedelta(minutes=EXPIRY_MINUTES):
        return False, "expired"

    return True, ""


def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID


@app.get("/")
async def read_index():
    if os.path.exists("index.html"):
        return FileResponse("index.html")
    return {"status": "ok", "message": "Fikat Bingo service running"}


@app.get("/health")
async def health_check():
    return {"status": "ok"}


@app.post(WEBHOOK_PATH)
@app.post("/tg/webhook")
@app.post("/tg-webhook")
async def telegram_webhook(request: Request):
    if not bot:
        raise HTTPException(status_code=503, detail="Bot token is not configured.")
    data = await request.json()
    logger.info("Incoming Telegram update: %s", data)
    update = types.Update.model_validate(data)
    await dp.feed_update(bot, update)
    return {"ok": True}


@app.post("/webhook")
async def webhook_receiver(payload: dict):
    logger.info("Received webhook payload: %s", payload)
    raw_text = (
        payload.get("message")
        or payload.get("sms")
        or payload.get("text")
        or str(payload)
    )
    amount = extract_amount_from_sms(str(raw_text))
    tx_ref = extract_tx_reference(str(raw_text))

    if bot and ADMIN_ID:
        try:
            await bot.send_message(
                ADMIN_ID,
                f"📩 Webhook SMS ደርሷል\n"
                f"መጠን: {amount if amount is not None else 'አልተገኘም'}\n"
                f"ማጣቀሻ: {tx_ref or 'አልተገኘም'}\n"
                f"ጽሑፍ: {raw_text}",
            )
        except Exception as e:
            logger.error("Failed to send webhook notification to admin: %s", e)

    return {"status": "received", "amount": amount, "tx_ref": tx_ref}


@app.post("/verify-payment")
async def verify_payment(payload: PaymentPayload):
    if payload.amount < MIN_DEPOSIT:
        raise HTTPException(status_code=400, detail=f"Minimum deposit is {MIN_DEPOSIT} ETB.")

    try:
        payment_time = datetime.strptime(payload.timestamp, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid timestamp format.")

    age = datetime.now() - payment_time
    if age < timedelta(seconds=0) or age > timedelta(minutes=EXPIRY_MINUTES):
        raise HTTPException(status_code=400, detail="Transaction expired (over 10 minutes).")

    upsert_user(payload.user_id)

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("BEGIN TRANSACTION")
        cursor.execute(
            "SELECT 1 FROM processed_api_tx WHERE transaction_id = ?",
            (payload.transaction_id,),
        )
        if cursor.fetchone() is not None:
            conn.rollback()
            raise HTTPException(status_code=400, detail="Transaction already processed.")

        cursor.execute(
            """
            INSERT INTO processed_api_tx (transaction_id, user_id, amount, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (payload.transaction_id, payload.user_id, payload.amount, datetime.now().isoformat()),
        )
        cursor.execute(
            """
            UPDATE users
            SET points = points + ?
            WHERE id = ?
            """,
            (payload.amount, payload.user_id),
        )
        cursor.execute(
            """
            INSERT INTO history (user_id, entry, created_at)
            VALUES (?, ?, ?)
            """,
            (
                payload.user_id,
                f"API Deposit: +{payload.amount:.2f} ETB (Tx: {payload.transaction_id})",
                datetime.now().isoformat(),
            ),
        )
        conn.commit()
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        conn.close()

    new_bal = get_user_balance(payload.user_id)
    try:
        if bot:
            await bot.send_message(
                payload.user_id,
                f"✅ ክፍያዎ በሲስተሙ ተረጋግጧል! {payload.amount:.2f} ETB ወደ ሂሳብዎ ገብቷል።\n"
                f"አዲስ ባላንስ: {new_bal:.2f} ETB",
            )
    except Exception as e:
        logger.error("Failed to notify user %s: %s", payload.user_id, e)

    return {"status": "success", "message": "Payment verified and balance updated.", "balance": new_bal}


@app.on_event("startup")
async def on_startup():
    init_db()
    if bot:
        await bot.set_webhook(url=WEBHOOK_URL, drop_pending_updates=True)
        logger.info("Telegram webhook configured at: %s", WEBHOOK_URL)
    else:
        logger.error("Bot could not be initialized due to missing token.")


@app.on_event("shutdown")
async def on_shutdown():
    if bot:
        try:
            await bot.delete_webhook()
        except Exception as e:
            logger.error("Failed to delete webhook on shutdown: %s", e)
        await bot.session.close()


@dp.message(Command("start"))
async def start_command(message: types.Message):
    user = message.from_user
    if not user:
        return

    referrer_id: int | None = None
    if message.text:
        parts = message.text.split(maxsplit=1)
        if len(parts) == 2 and parts[1].strip().isdigit():
            candidate_ref = int(parts[1].strip())
            if candidate_ref != user.id and user_exists(candidate_ref):
                referrer_id = candidate_ref

    upsert_user(user.id, user.username or "", referrer=referrer_id)

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Play", web_app=WebAppInfo(url=WEB_APP_URL))]
        ]
    )
    await message.answer(WELCOME_TEXT, reply_markup=keyboard)


@dp.message(Command("admin"))
async def admin_panel(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COUNT(*) AS cnt, COALESCE(SUM(points), 0) AS total_bal FROM users"
    )
    row = cursor.fetchone()
    locked_count = len(get_locked_vip_cards(50))
    conn.close()

    panel_text = (
        "🛠️ የአስተዳዳሪ ፓነል (Admin Panel)\n\n"
        f"👥 ጠቅላላ ተጠቃሚዎች: {row['cnt']}\n"
        f"💰 ጠቅላላ ተጠቃሚ ባላንስ: {float(row['total_bal']):.2f} ETB\n"
        f"🔒 የተቆለፉ የ50 ብር VIP ካርቴላዎች: {locked_count}/1250\n\n"
        "ትዕዛዞች:\n"
        "• /users — የተጠቃሚዎች ዝርዝር\n"
        "• /addbal <user_id> <amount> — ባላንስ መጨመር\n"
        "• /setbal <user_id> <amount> — ባላንስ ማስተካከል\n"
        "• /resetvip — የVIP ዙር ማጽዳት"
    )
    await message.answer(panel_text)


@dp.message(Command("users"))
async def admin_list_users(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, username, points FROM users ORDER BY id DESC LIMIT 30"
    )
    rows = cursor.fetchall()
    cursor.execute("SELECT COUNT(*) AS total FROM users")
    total_count = cursor.fetchone()["total"]
    conn.close()

    if not rows:
        await message.answer("ምንም የተመዘገበ ተጠቃሚ የለም።")
        return

    lines = ["📋 የተመዘገቡ ተጠቃሚዎች:"]
    for r in rows:
        uname = f"@{r['username']}" if r["username"] else "No username"
        lines.append(f"• {r['id']} | {uname} | {float(r['points']):.2f} ETB")

    if total_count > 30:
        lines.append(f"\n... እና ሌሎች {total_count - 30} ተጠቃሚዎች")

    await message.answer("\n".join(lines))


@dp.message(Command("addbal"))
async def admin_add_balance(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 3:
        await message.answer("አጠቃቀም፡ /addbal <user_id> <amount>")
        return

    target_id_str, amount_str = parts[1], parts[2]
    if not target_id_str.isdigit():
        await message.answer("user_id ቁጥር መሆን አለበት።")
        return
    target_id = int(target_id_str)

    try:
        amount = float(amount_str)
    except ValueError:
        await message.answer("መጠኑ ትክክለኛ ቁጥር መሆን አለበት።")
        return

    if not user_exists(target_id):
        await message.answer(f"ተጠቃሚ {target_id} አልተገኘም።")
        return

    if not update_user_balance(target_id, amount):
        await message.answer("ባላንስ ከዜሮ በታች ሊሆን አይችልም።")
        return

    new_bal = get_user_balance(target_id)
    add_history(target_id, f"Admin adjustment: {amount:+.2f} ETB")

    await message.answer(
        f"✅ ለ {target_id} {amount:+.2f} ETB ተጨምሯል።\nአዲስ ባላንስ: {new_bal:.2f} ETB"
    )
    try:
        if bot:
            await bot.send_message(
                target_id,
                f"💰 ወደ ሂሳብዎ {amount:+.2f} ETB ገብቷል። አዲስ ባላንስ: {new_bal:.2f} ETB",
            )
    except Exception as e:
        logger.error("Failed to notify user %s: %s", target_id, e)


@dp.message(Command("setbal"))
async def admin_set_balance(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 3:
        await message.answer("አጠቃቀም፡ /setbal <user_id> <amount>")
        return

    target_id_str, amount_str = parts[1], parts[2]
    if not target_id_str.isdigit():
        await message.answer("user_id ቁጥር መሆን አለበት።")
        return
    target_id = int(target_id_str)

    try:
        amount = float(amount_str)
    except ValueError:
        await message.answer("መጠኑ ትክክለኛ ቁጥር መሆን አለበት።")
        return

    if not user_exists(target_id):
        await message.answer(f"ተጠቃሚ {target_id} አልተገኘም።")
        return

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET points = ? WHERE id = ?", (amount, target_id))
    conn.commit()
    conn.close()
    add_history(target_id, f"Admin set balance: {amount:.2f} ETB")

    await message.answer(
        f"✅ የ {target_id} ባላንስ ወደ {amount:.2f} ETB ተቀይሯል።"
    )


@dp.message(Command("resetvip"))
async def admin_reset_vip(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    reset_vip_round(50)
    await message.answer(
        "🔓 የ50 ብር VIP የተቆለፉ ካርቴላዎች ተከፍተዋል/ተጸድተዋል።"
    )


@dp.message(Command("lock"))
async def lock_vip_command(message: types.Message):
    user_id = message.from_user.id
    upsert_user(user_id, message.from_user.username or "")
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        locked = get_locked_vip_cards(50)
        await message.answer(
            "🔒 የVIP ካርቴላ መቆለፊያ\n"
            "ለመቆለፍ፡ /lock 12 ወይም /lock 12,45\n"
            f"አሁን የተቆለፉ ካርቴላዎች ({len(locked)}): {locked[:25]}"
        )
        return

    raw_nums = [
        x.strip() for x in parts[1].replace(" ", "").split(",") if x.strip()
    ]
    if not all(x.isdigit() for x in raw_nums):
        await message.answer(
            "እባክዎ የካርቴላ ቁጥሮችን በቁጥር ብቻ ያስገቡ (ለምሳሌ /lock 5,18)።"
        )
        return

    card_nums = [int(x) for x in raw_nums]
    ok, msg = reserve_and_lock_vip_cards(user_id, card_nums, stake=50)
    await message.answer(msg)


@dp.message(Command("menu"))
async def show_menu(message: types.Message):
    user_id = message.from_user.id
    upsert_user(user_id, message.from_user.username or "")
    await message.answer(
        "ዋና ትዕዛዞች፡\n"
        "• /play — ጨዋታ መጀመር\n"
        "• /balance — ባላንስ ማየት\n"
        "• /deposit — ሂሳብ መሙላት\n"
        "• /withdraw <መጠን> <ስልክ/አካውንት> — ገንዘብ ማውጣት\n"
        "• /lock <ቁጥር> — VIP ካርቴላ መቆለፍ\n"
        "• /history — የግብይት ታሪክ\n"
        "• /invite — ጓደኛ መጋበዝ"
    )


@dp.message(Command("balance"))
async def check_balance(message: types.Message):
    user_id = message.from_user.id
    upsert_user(user_id, message.from_user.username or "")
    balance = get_user_balance(user_id)
    await message.answer(f"የአሁኑ ቀሪ ሂሳብዎ: {balance:.2f} ETB")


@dp.message(Command("deposit"))
async def deposit_prompt(message: types.Message):
    upsert_user(message.from_user.id, message.from_user.username or "")
    deposit_text = (
        "ለሂሳብ መሙላት የቴሌብር ወይም የባንክ ክፍያ ያከናውኑ።\n"
        f"ከዚህ በታች ያለውን ቁጥር ({TELEBIRR_NUMBER}) ወይም CBE ({CBE_ACCOUNT}) ኮፒ ያድርጉና ይክፈሉ።\n\n"
        "የሜሴጅ ደረሰኝ በቦቱ ላይ ይላኩ።\n"
        f"• ዝቅተኛው ዲፖዚት: {MIN_DEPOSIT:.0f} ብር\n"
        f"• የደረሰኝ ማብቂያ ጊዜ: {EXPIRY_MINUTES} ደቂቃ ብቻ\n"
        "• ፎቶ አይቀበልም"
    )
    deposit_menu = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=f"📞 {TELEBIRR_NUMBER} ኮፒ ለማድረግ እዚህ ይጫኑ",
                    callback_data="copy_number",
                )
            ]
        ]
    )
    await message.answer(deposit_text, reply_markup=deposit_menu)


@dp.callback_query(F.data == "copy_number")
async def send_telebirr_number(callback: types.CallbackQuery):
    await callback.message.answer(
        f"የቴሌብር ቁጥር፡ {TELEBIRR_NUMBER}\n(ይህንን ቁጥር ለረጅም ጊዜ በመጫን ኮፒ ያድርጉ)"
    )
    await callback.answer()


@dp.message(F.photo)
async def reject_photo_receipt(message: types.Message):
    await message.answer("ፎቶ ደረሰኝ አይቀበልም። እባክዎ የSMS ጽሑፍ ደረሰኝ ብቻ ይላኩ።")


@dp.message(F.text & ~F.text.startswith("/"))
async def handle_text_and_sms(message: types.Message):
    text = message.text.strip()
    user_id = message.from_user.id
    upsert_user(user_id, message.from_user.username or "")

    is_valid, reason = is_valid_payment_sms(text)
    if not is_valid:
        logger.info("SMS rejected for user %s due to reason: %s", user_id, reason)
        return

    amount = extract_amount_from_sms(text)
    if amount is None or amount < MIN_DEPOSIT:
        return

    normalized_sms = " ".join(text.lower().split())
    sms_hash = hashlib.sha256(normalized_sms.encode("utf-8")).hexdigest()
    tx_ref = extract_tx_reference(text)

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("BEGIN TRANSACTION")
        cursor.execute(
            "SELECT 1 FROM used_sms WHERE sms_hash = ? OR (? IS NOT NULL AND tx_ref = ?)",
            (sms_hash, tx_ref, tx_ref),
        )
        if cursor.fetchone() is not None:
            conn.rollback()
            await message.answer("⚠️ ይህ ደረሰኝ ቀድሞ ጥቅም ላይ ውሏል።")
            return

        await message.answer("⏳ ደረሰኙ እየተመረመረ ነው...")
        await asyncio.sleep(1.0)

        now_iso = datetime.now().isoformat()
        cursor.execute(
            """
            INSERT INTO used_sms (sms_hash, tx_ref, user_id, amount, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (sms_hash, tx_ref, user_id, amount, now_iso),
        )
        cursor.execute(
            "UPDATE users SET points = points + ? WHERE id = ?",
            (amount, user_id),
        )
        cursor.execute(
            "INSERT INTO history (user_id, entry, created_at) VALUES (?, ?, ?)",
            (user_id, f"Deposit: +{amount:.2f} ETB", now_iso),
        )
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error("SMS deposit error: %s", e)
        return
    finally:
        conn.close()

    new_bal = get_user_balance(user_id)
    await message.answer(
        f"✅ ክፍያዎ ተረጋግጧል! +{amount:.2f} ETB ገብቷል።\n"
        f"አዲስ ባላንስ: {new_bal:.2f} ETB\n\n"
        "ለመጫወት Open App ይጫኑ።"
    )
    try:
        if bot:
            await bot.send_message(
                ADMIN_ID,
                f"🚨 አዲስ ክፍያ ገቢ ተደርጓል!\n"
                f"ተጠቃሚ: @{message.from_user.username or 'N/A'} ({user_id})\n"
                f"መጠን: {amount:.2f} ETB",
            )
    except Exception as e:
        logger.error("Failed to send admin notification: %s", e)


@dp.message(Command("play"))
async def play_bingo(message: types.Message):
    user_id = message.from_user.id
    upsert_user(user_id, message.from_user.username or "")
    balance = get_user_balance(user_id)

    if balance < 20:
        await message.answer(
            "የመጫወቻ ዝቅተኛው ዋጋ 20 ብር ነው። እባክዎ መጀመሪያ የሜሴጅ ደረሰኝ በቦቱ ላይ በመላክ ሂሳብ ይሙሉ።"
        )
        return

    bet_amount = 20.0
    win_amount = 40.0
    commission_rate = 0.05

    update_user_balance(user_id, -bet_amount)
    update_user_balance(user_id, win_amount)
    add_history(
        user_id,
        f"Played Bingo: Bet {bet_amount:.2f}, Won {win_amount:.2f} ETB",
    )

    new_bal = get_user_balance(user_id)
    await message.answer(
        f"ጨዋታው ተጀምሯል! አሸንፈዋል! {win_amount:.2f} ብር አግኝተዋል።\n"
        f"አዲስ ባላንስ: {new_bal:.2f} ETB"
    )

    referrer_id = get_referrer(user_id)
    if referrer_id and user_exists(referrer_id):
        commission = win_amount * commission_rate
        update_user_balance(referrer_id, commission)
        add_history(
            referrer_id,
            f"Referral commission: +{commission:.2f} ETB (win from @{message.from_user.username or user_id})",
        )
        try:
            if bot:
                await bot.send_message(
                    referrer_id,
                    f"🎉 እንኳን ደስ አለዎት! የጋበዙት ሰው በማሸነፉ 5% ኮሚሽን ({commission:.2f} ብር) አግኝተዋል።",
                )
        except Exception as e:
            logger.error("Failed to notify referrer: %s", e)


@dp.message(Command("withdraw"))
async def withdraw_prompt(message: types.Message):
    user_id = message.from_user.id
    upsert_user(user_id, message.from_user.username or "")
    parts = message.text.split()

    if len(parts) < 3:
        await message.answer(
            f"ገንዘብ ለማውጣት በሚከተለው መንገድ ይላኩ፡\n"
            f"/withdraw <መጠን> <ስልክ ወይም የባንክ አካውንት>\n"
            f"ምሳሌ፡ /withdraw 50 0912345678\n"
            f"ዝቅተኛ የመውጫ መጠን፡ {MIN_WITHDRAWAL:.0f} ብር"
        )
        return

    try:
        amount = float(parts[1])
    except ValueError:
        await message.answer("መጠኑ ትክክለኛ ቁጥር መሆን አለበት።")
        return

    destination = " ".join(parts[2:]).strip()
    if amount < MIN_WITHDRAWAL:
        await message.answer(f"ዝቅተኛው የመውጫ መጠን {MIN_WITHDRAWAL:.0f} ብር ነው።")
        return

    current_bal = get_user_balance(user_id)
    if current_bal < amount:
        await message.answer(
            f"⚠️ በቂ ባላንስ የለዎትም። የአሁኑ ባላንስዎ፡ {current_bal:.2f} ETB ነው።"
        )
        return

    if not update_user_balance(user_id, -amount):
        await message.answer("ባላንስ ማስተካከል አልተቻለም።")
        return

    new_bal = get_user_balance(user_id)
    add_history(user_id, f"Withdraw: -{amount:.2f} ETB to {destination}")

    await message.answer(
        f"✅ የ {amount:.2f} ETB የመውጫ ጥያቄዎ ተቀባይነት አግኝቶ ከባላንስዎ ተቀንሷል።\n"
        f"መድረሻ፡ {destination}\n"
        f"ቀሪ ባላንስ፡ {new_bal:.2f} ETB"
    )
    try:
        if bot:
            await bot.send_message(
                ADMIN_ID,
                f"💸 የመውጫ ጥያቄ!\n"
                f"ተጠቃሚ፡ @{message.from_user.username or 'N/A'} ({user_id})\n"
                f"መጠን፡ {amount:.2f} ETB\n"
                f"መድረሻ፡ {destination}",
            )
    except Exception as e:
        logger.error("Failed to send withdraw notification: %s", e)


@dp.message(Command("invite"))
async def invite_friends(message: types.Message):
    if not bot:
        return
    bot_info = await bot.get_me()
    await message.answer(
        f"ጓደኞችዎን በመጋበዝ ኮሚሽን ያግኙ! የእርስዎ መጋበዣ ሊንክ:\n"
        f"https://t.me/{bot_info.username}?start={message.from_user.id}"
    )


@dp.message(Command("help"))
async def how_to_play(message: types.Message):
    instructions = (
        "የጨዋታው ህጎች:\n"
        f"1. መጀመሪያ የቴሌብር/ባንክ የሜሴጅ ደረሰኝ በቦቱ ላይ በመላክ ሂሳብ ይሙሉ (ቢያንስ {MIN_DEPOSIT:.0f} ብር፤ በ{EXPIRY_MINUTES} ደቂቃ ውስጥ)።\n"
        "2. /play በመጠቀም ጨዋታውን ይጀምሩ።\n"
        "3. ለ50 ብር VIP ጨዋታ /lock <ቁጥር> በመጠቀም እስከ 2 ካርቴላ መቆለፍ ይችላሉ።\n"
        f"4. ገንዘብ ለማውጣት /withdraw <መጠን> <ስልክ/አካውንት> ይጠቀሙ (ቢያንስ {MIN_WITHDRAWAL:.0f} ብር)።\n\n"
        "ማሳሰቢያ፡ የጋበዙት ሰው ሲያሸንፍ 5% የሽልማት ድርሻ ያገኛሉ።"
    )
    await message.answer(instructions)


@dp.message(Command("history"))
async def show_history(message: types.Message):
    user_id = message.from_user.id
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT entry FROM history WHERE user_id = ? ORDER BY id DESC LIMIT 20",
        (user_id,),
    )
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        await message.answer("ምንም አይነት የግብይት ታሪክ የለም።")
    else:
        history_text = "\n".join(f"• {r['entry']}" for r in rows)
        await message.answer(f"የግብይት ታሪክዎ:\n{history_text}")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "bot:app",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 3000)),
        reload=False,
    )