import sqlite3
import time
import uuid


DB_NAME = "world.db"


# ---------- CONNECTION ----------

def get_connection():
    return sqlite3.connect(DB_NAME)


# ---------- INIT ----------

def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS identities (
            id TEXT PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at REAL NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at REAL NOT NULL
    )
    """)

    conn.commit()
    conn.close()




# ---------- IDENTITY QUERIES ----------

def get_identity(user_id, username):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT name, room, created_at FROM identities WHERE user_id = ?",
        (user_id,)
    )
    row = cur.fetchone()
    conn.close()

    if row:
        return {
            "name": row[0],
            "room": row[1],
            "created_at": row[2]
        }

    return None


def create_identity(user_id, username):
    conn = get_connection()
    cur = conn.cursor()

    created_at = time.time()

    cur.execute(
        "INSERT INTO identities (user_id, name, room, created_at) VALUES (?,?,?,?)",
        (user_id, None, "town", created_at)
    )

    conn.commit()
    conn.close()

    return {
        "name": None,
        "room": "town",
        "created_at": created_at
    }


def update_name(user_id, name):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "UPDATE identities SET name = ? WHERE user_id = ?",
        (name, user_id)
    )

    conn.commit()
    conn.close()


def update_room(user_id, room):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "UPDATE identities SET room = ? WHERE user_id = ?",
        (room, user_id)
    )

    conn.commit()
    conn.close()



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
        # username already exists
        return None


def get_user_by_username(username):
    conn = get_connection()
    cur = conn.cursor()


    cur.execute(
        "SELECT id, username, password_hash, created_at FROM users WHERE username = ?",
        (username,)
    )
    return cur.fetchone()  # returns tuple or None


def get_user_by_username(username):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, username, password_hash, created_at FROM users WHERE username = ?", (username,))
    return cur.fetchone()





    
