import sqlite3
from datetime import datetime

DB_NAME = "bot_database.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # Users table for balance management and referrals
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        username TEXT,
        points REAL DEFAULT 0.0,
        referrer INTEGER
    )
    """)
    # Used SMS / transactions table to prevent duplicate balance additions
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS used_sms (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tx_id TEXT NOT NULL UNIQUE,
        sender TEXT,
        amount REAL NOT NULL,
        raw_message TEXT,
        created_at TEXT NOT NULL
    )
    """)

    # Ensure 'referrer' column exists even if 'users' table was created earlier
    cursor.execute("PRAGMA table_info(users)")
    columns = [col["name"] for col in cursor.fetchall()]
    if "referrer" not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN referrer INTEGER")

    # VIP 50 ETB locked cards table (cards 1 to 1250)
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
    cursor.execute("""
    INSERT INTO users (id, username, points, referrer)
    VALUES (?, ?, ?, ?)
    ON CONFLICT(id) DO UPDATE SET
        username = COALESCE(NULLIF(excluded.username, ''), users.username),
        referrer = COALESCE(users.referrer, excluded.referrer)
    """, (user_id, username, default_points, referrer))
    conn.commit()
    conn.close()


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

    cursor.execute("UPDATE users SET points = ? WHERE id = ?", (new_balance, user_id))
    conn.commit()
    conn.close()
    return True


def add_balance(user_id: int, amount: float) -> tuple[bool, str, float | None]:
    """Add positive balance to a user's points for /addbalance."""
    if amount <= 0:
        return False, "የሚጨመረው መጠን ከ0 በላይ መሆን አለበት።", None

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT points FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        if not row:
            return False, "የተጠቃሚ መረጃ አልተገኘም።", None

        new_balance = float(row["points"]) + float(amount)
        cursor.execute(
            "UPDATE users SET points = ? WHERE id = ?",
            (new_balance, user_id),
        )
        conn.commit()
        return True, "ባላንስ በተሳካ ሁኔታ ተጨምሯል።", new_balance
    except Exception as e:
        conn.rollback()
        return False, f"ስህተት አጋጥሟል: {e}", None
    finally:
        conn.close()


def remove_balance(user_id: int, amount: float) -> tuple[bool, str, float | None]:
    """Deduct positive balance from a user's points for /removebalance without going below 0."""
    if amount <= 0:
        return False, "የሚቀነሰው መጠን ከ0 በላይ መሆን አለበት።", None

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT points FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        if not row:
            return False, "የተጠቃሚ መረጃ አልተገኘም።", None

        current_balance = float(row["points"])
        if current_balance < float(amount):
            return False, "ተጠቃሚው በቂ ባላንስ የለውም።", current_balance

        new_balance = current_balance - float(amount)
        cursor.execute(
            "UPDATE users SET points = ? WHERE id = ?",
            (new_balance, user_id),
        )
        conn.commit()
        return True, "ባላንስ በተሳካ ሁኔታ ተቀንሷል።", new_balance
    except Exception as e:
        conn.rollback()
        return False, f"ስህተት አጋጥሟል: {e}", None
    finally:
        conn.close()


def is_vip_game_time(now: datetime | None = None) -> bool:
    """
    VIP 50 ETB play schedule:
    Friday (4), Saturday (5), Sunday (6) starting at 16:00 (10:00 Ethiopian local time).
    Before that, players can reserve & lock cards (up to 1250).
    """
    current = now or datetime.now()
    return current.weekday() in (4, 5, 6) and current.hour >= 16


def get_locked_vip_cards(stake: int = 50) -> list[int]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT card_number FROM vip_cards
    WHERE stake = ? AND is_locked = 1
    ORDER BY card_number ASC
    """, (stake,))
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

        conn.commit()
        return True, "ካርቴላዎት በተሳካ ሁኔታ ተይዞ ተቆልፏል።"
    except Exception as e:
        conn.rollback()
        return False, f"ስህተት አጋጥሟል: {e}"
    finally:
        conn.close()


def reset_vip_round(stake: int = 50):
    """Call after a VIP round finishes to unlock cards for the next round."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM vip_cards WHERE stake = ?", (stake,))
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully with locking mechanisms.")