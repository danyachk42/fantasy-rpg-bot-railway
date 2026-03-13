#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Database layer — supports PostgreSQL (DATABASE_URL) with SQLite fallback."""

import os, logging
from bot import CLASSES # CLASSES will be imported here

logger = logging.getLogger(__name__)

# ── Connection ──
DATABASE_URL = os.environ.get("DATABASE_URL", "")
USE_PG = DATABASE_URL.startswith("postgres")

if USE_PG:
    try:
        import psycopg2
        import psycopg2.extras
    except ImportError:
        # Fallback to sqlite if psycopg2 is not available even if DATABASE_URL is set
        # This prevents the bot from crashing if dependencies are missing
        logger.error("psycopg2 not found, falling back to SQLite")
        USE_PG = False
        import sqlite3
    
    if USE_PG and DATABASE_URL.startswith("postgres://"):
        # Railway sometimes gives postgres:// but psycopg2 needs postgresql://
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)
else:
    import sqlite3

def get_conn():
    if USE_PG:
        return psycopg2.connect(DATABASE_URL)
    else:
        conn = sqlite3.connect("fantasy_rpg.db")
        conn.row_factory = sqlite3.Row
        return conn

def _ph(n=1):
    """Return placeholder(s) for queries: %s for PG, ? for SQLite."""
    p = "%s" if USE_PG else "?"
    return ", ".join([p] * n)

def _row_to_dict(row):
    if row is None:
        return None
    if USE_PG:
        return dict(row)
    else:
        return dict(row)

# ── Init ──
def init_db():
    conn = get_conn()
    cur = conn.cursor()

    if USE_PG:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS players (
                user_id BIGINT PRIMARY KEY,
                username TEXT NOT NULL,
                class TEXT NOT NULL,
                level INTEGER DEFAULT 1,
                exp INTEGER DEFAULT 0,
                hp INTEGER NOT NULL,
                max_hp INTEGER NOT NULL,
                attack INTEGER NOT NULL,
                defense INTEGER NOT NULL,
                gold INTEGER DEFAULT 0,
                artifacts INTEGER DEFAULT 0,
                weapon TEXT DEFAULT '',
                armor TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT NOW()
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                user_id BIGINT,
                item_id TEXT,
                quantity INTEGER,
                PRIMARY KEY (user_id, item_id)
            )
        """)
    else:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS players (
                user_id INTEGER PRIMARY KEY,
                username TEXT NOT NULL,
                class TEXT NOT NULL,
                level INTEGER DEFAULT 1,
                exp INTEGER DEFAULT 0,
                hp INTEGER NOT NULL,
                max_hp INTEGER NOT NULL,
                attack INTEGER NOT NULL,
                defense INTEGER NOT NULL,
                gold INTEGER DEFAULT 0,
                artifacts INTEGER DEFAULT 0,
                weapon TEXT DEFAULT '',
                armor TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                user_id INTEGER,
                item_id TEXT,
                quantity INTEGER,
                PRIMARY KEY (user_id, item_id)
            )
        """)

    # Migrate: add weapon/armor columns if missing
    try:
        cur.execute("ALTER TABLE players ADD COLUMN weapon TEXT DEFAULT ''")
    except Exception:
        if USE_PG:
            conn.rollback()
    try:
        cur.execute("ALTER TABLE players ADD COLUMN armor TEXT DEFAULT ''")
    except Exception:
        if USE_PG:
            conn.rollback()

    conn.commit()
    cur.close()
    conn.close()
    logger.info(f"DB initialized ({'PostgreSQL' if USE_PG else 'SQLite'})")

# ── Player CRUD ──
def create_player(user_id: int, username: str, selected_class: str):
    c = CLASSES[selected_class]
    conn = get_conn()
    cur = conn.cursor()
    if USE_PG:
        cur.execute(
            "INSERT INTO players (user_id, username, class, hp, max_hp, attack, defense) VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
            (user_id, username, selected_class, c["hp"], c["hp"], c["attack"], c["defense"])
        )
    else:
        cur.execute(
            "INSERT OR IGNORE INTO players (user_id, username, class, hp, max_hp, attack, defense) VALUES (?,?,?,?,?,?,?)",
            (user_id, username, selected_class, c["hp"], c["hp"], c["attack"], c["defense"])
        )
    conn.commit()
    cur.close()
    conn.close()

def get_player(user_id: int):
    conn = get_conn()
    if USE_PG:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    else:
        cur = conn.cursor()
    cur.execute(f"SELECT * FROM players WHERE user_id = {_ph()}", (user_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    return _row_to_dict(row)

def update_player(user_id: int, **kwargs):
    if not kwargs:
        return
    conn = get_conn()
    cur = conn.cursor()
    if USE_PG:
        fields = ", ".join([f"{k} = %s" for k in kwargs])
        values = list(kwargs.values()) + [user_id]
        cur.execute(f"UPDATE players SET {fields} WHERE user_id = %s", values)
    else:
        fields = ", ".join([f"{k} = ?" for k in kwargs])
        values = list(kwargs.values()) + [user_id]
        cur.execute(f"UPDATE players SET {fields} WHERE user_id = ?", values)
    conn.commit()
    cur.close()
    conn.close()


def level_up_player(user_id: int):
    player = get_player(user_id)
    if not player:
        return False
    current_level = player["level"]
    exp_needed = 80 + current_level * 40
    if player["exp"] >= exp_needed:
        cls_info = CLASSES[player["class"]]
        level_bonuses = cls_info.get("level_bonuses", {}).get(current_level + 1, {})

        hp_gain = level_bonuses.get("hp", 0)
        atk_gain = level_bonuses.get("attack", 0)
        def_gain = level_bonuses.get("defense", 0)
        new_max_hp = player["max_hp"] + hp_gain
        update_player(
            user_id,
            level=player["level"] + 1,
            exp=player["exp"] - exp_needed,
            max_hp=new_max_hp,
            hp=new_max_hp,
            attack=player["attack"] + atk_gain,
            defense=player["defense"] + def_gain,
        )
        return True
    return False

def reset_player(user_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(f"DELETE FROM players WHERE user_id = {_ph()}", (user_id,))
    cur.execute(f"DELETE FROM inventory WHERE user_id = {_ph()}", (user_id,))
    conn.commit()
    cur.close()
    conn.close()

# ── Inventory ──
def get_inventory(user_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(f"SELECT item_id, quantity FROM inventory WHERE user_id = {_ph()}", (user_id,))
    inv = {row[0]: row[1] for row in cur.fetchall()}
    cur.close()
    conn.close()
    return inv

def add_item(user_id: int, item_id: str, quantity: int):
    conn = get_conn()
    cur = conn.cursor()
    if USE_PG:
        cur.execute(
            "INSERT INTO inventory (user_id, item_id, quantity) VALUES (%s,%s,%s) "
            "ON CONFLICT (user_id, item_id) DO UPDATE SET quantity = inventory.quantity + EXCLUDED.quantity",
            (user_id, item_id, quantity)
        )
    else:
        cur.execute(
            "INSERT OR REPLACE INTO inventory (user_id, item_id, quantity) VALUES (?,?, "
            "COALESCE((SELECT quantity FROM inventory WHERE user_id=? AND item_id=?),0)+?)",
            (user_id, item_id, user_id, item_id, quantity)
        )
    conn.commit()
    cur.close()
    conn.close()

def remove_item(user_id: int, item_id: str, quantity: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(f"UPDATE inventory SET quantity = quantity - {_ph()} WHERE user_id = {_ph()} AND item_id = {_ph()}", (quantity, user_id, item_id))
    cur.execute(f"DELETE FROM inventory WHERE quantity <= 0")
    conn.commit()
    cur.close()
    conn.close()
