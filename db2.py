import sqlite3
import time
import uuid

DB_NAME = "world.db"


def get_connection():
    return sqlite3.connect(DB_NAME)


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    # Authentication table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        created_at REAL NOT NULL
    )
    """)

    # World state table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS world_state (
        user_id TEXT PRIMARY KEY,
        name TEXT,
        room TEXT NOT NULL,
        created_at REAL NOT NULL,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
    """)

    conn.commit()
    conn.close()


# ---------- AUTH ----------

def create_user(username, password_hash):
    conn = get_connection()
    cur = conn.cursor()

    user_id = str(uuid.uuid4())
    created_at = time.time()

    try:
        cur.execute(
            "INSERT INTO users (id, username, password_hash, created_at) VALUES (?, ?, ?, ?)",
            (user_id, username, password_hash, created_at)
        )
        conn.commit()
        return user_id
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def get_user_by_username(username):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT id, username, password_hash FROM users WHERE username = ?",
        (username,)
    )
    row = cur.fetchone()
    conn.close()
    return row


# ---------- WORLD STATE ----------

def get_world_state(user_id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT name, room FROM world_state WHERE user_id = ?",
        (user_id,)
    )
    row = cur.fetchone()
    conn.close()

    if row:
        return {"name": row[0], "room": row[1]}
    return None


def create_world_state(user_id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO world_state (user_id, name, room, created_at) VALUES (?, ?, ?, ?)",
        (user_id, None, "town", time.time())
    )

    conn.commit()
    conn.close()

    return {"name": None, "room": "town"}


def update_name(user_id, name):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE world_state SET name = ? WHERE user_id = ?",
        (name, user_id)
    )
    conn.commit()
    conn.close()


def update_room(user_id, room):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE world_state SET room = ? WHERE user_id = ?",
        (room, user_id)
    )
    conn.commit()
    conn.close()