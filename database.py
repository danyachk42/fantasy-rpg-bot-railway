import os, logging

logger = logging.getLogger(__name__)

# ── Connection ──
DATABASE_URL = os.environ.get("DATABASE_URL", "")
USE_PG = DATABASE_URL.startswith("postgres")

if USE_PG:
    import psycopg2, psycopg2.extras
    # Railway sometimes gives postgres:// but psycopg2 needs postgresql://
    if DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

    class ConnectionManager:
        def __init__(self, db_url):
            self.db_url = db_url
            self.conn = None

        def __enter__(self):
            self.conn = psycopg2.connect(self.db_url)
            return self.conn

        def __exit__(self, exc_type, exc_val, exc_tb):
            if exc_type:
                self.conn.rollback()
            else:
                self.conn.commit()
            self.conn.close()

    def get_conn():
        return ConnectionManager(DATABASE_URL)

else:
    import sqlite3

    class ConnectionManager:
        def __init__(self, db_path):
            self.db_path = db_path
            self.conn = None

        def __enter__(self):
            self.conn = sqlite3.connect(self.db_path)
            self.conn.row_factory = sqlite3.Row
            return self.conn

        def __exit__(self, exc_type, exc_val, exc_tb):
            if exc_type:
                self.conn.rollback()
            else:
                self.conn.commit()
            self.conn.close()

    def get_conn():
        return ConnectionManager("fantasy_rpg.db")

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
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                if USE_PG:
                    print(f"[DEBUG] Attempting to initialize PostgreSQL database. DATABASE_URL: {DATABASE_URL}")
                    logger.info(f"Attempting to initialize PostgreSQL database. DATABASE_URL: {DATABASE_URL}")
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
                            weapon TEXT DEFAULT 
                            armor TEXT DEFAULT 
                            created_at TIMESTAMP DEFAULT NOW()
                        )
                    """)
                    print("[DEBUG] Executed CREATE TABLE IF NOT EXISTS players for PostgreSQL.")
                    logger.info("Executed CREATE TABLE IF NOT EXISTS players for PostgreSQL.")
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS inventory (
                            user_id BIGINT,
                            item_id TEXT,
                            quantity INTEGER,
                            PRIMARY KEY (user_id, item_id)
                        )
                    """)
                    print("[DEBUG] Executed CREATE TABLE IF NOT EXISTS inventory for PostgreSQL.")
                    logger.info("Executed CREATE TABLE IF NOT EXISTS inventory for PostgreSQL.")
                else:
                    logger.info("Attempting to initialize SQLite database.")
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
                            weapon TEXT DEFAULT 
                            armor TEXT DEFAULT 
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        )
                    """)
                    logger.info("Executed CREATE TABLE IF NOT EXISTS players for SQLite.")
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS inventory (
                            user_id INTEGER,
                            item_id TEXT,
                            quantity INTEGER,
                            PRIMARY KEY (user_id, item_id)
                        )
                    """)
                    logger.info("Executed CREATE TABLE IF NOT EXISTS inventory for SQLite.")

                # Migrate: add weapon/armor columns if missing
                try:
                    cur.execute("ALTER TABLE players ADD COLUMN weapon TEXT DEFAULT 
                except (psycopg2.errors.DuplicateColumn, sqlite3.OperationalError) as e:
                    if USE_PG and isinstance(e, psycopg2.errors.DuplicateColumn):
                        logger.warning("Column 'weapon' already exists in PostgreSQL.")
                    elif not USE_PG and "duplicate column name" in str(e):
                        logger.warning("Column 'weapon' already exists in SQLite.")
                    else:
                        raise

                try:
                    cur.execute("ALTER TABLE players ADD COLUMN armor TEXT DEFAULT 
                except (psycopg2.errors.DuplicateColumn, sqlite3.OperationalError) as e:
                    if USE_PG and isinstance(e, psycopg2.errors.DuplicateColumn):
                        logger.warning("Column 'armor' already exists in PostgreSQL.")
                    elif not USE_PG and "duplicate column name" in str(e):
                        logger.warning("Column 'armor' already exists in SQLite.")
                    else:
                        raise
            print(f"[DEBUG] DB initialized successfully ({\'PostgreSQL\' if USE_PG else \'SQLite\'}).")
            logger.info(f"DB initialized successfully ({\'PostgreSQL\' if USE_PG else \'SQLite\'}).")  except Exception as e:
        print(f"[DEBUG] Error initializing database: {e}")
        logger.error(f"Error initializing database: {e}")

# ── Player CRUD ──
def create_player(user_id: int, username: str, selected_class: str, classes: dict):
    c = classes[selected_class]
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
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
    except Exception as e:
        logger.error(f"Error creating player: {e}")

def get_player(user_id: int):
    try:
        with get_conn() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor if USE_PG else None) as cur:
                cur.execute(f"SELECT * FROM players WHERE user_id = {_ph()}", (user_id,))
                row = cur.fetchone()
                return _row_to_dict(row)
    except Exception as e:
        logger.error(f"Error getting player: {e}")
        return None

def update_player(user_id: int, **kwargs):
    if not kwargs:
        return
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                if USE_PG:
                    fields = ", ".join([f"{k} = %s" for k in kwargs])
                    values = list(kwargs.values()) + [user_id]
                    cur.execute(f"UPDATE players SET {fields} WHERE user_id = %s", values)
                else:
                    fields = ", ".join([f"{k} = ?" for k in kwargs])
                    values = list(kwargs.values()) + [user_id]
                    cur.execute(f"UPDATE players SET {fields} WHERE user_id = ?", values)
    except Exception as e:
        logger.error(f"Error updating player: {e}")

def level_up_player(user_id: int):
    player = get_player(user_id)
    if not player:
        return False
    exp_needed = 80 + player["level"] * 40
    if player["exp"] >= exp_needed:
        cls = player.get("class", "warrior")
        hp_gain = 12
        atk_gain = 2
        def_gain = 1
        if cls == "warrior":
            hp_gain = 18
            def_gain = 2
        elif cls == "mage":
            atk_gain = 4
            hp_gain = 8
        elif cls == "archer":
            atk_gain = 3
            hp_gain = 12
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
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(f"DELETE FROM players WHERE user_id = {_ph()}", (user_id,))
                cur.execute(f"DELETE FROM inventory WHERE user_id = {_ph()}", (user_id,))
    except Exception as e:
        logger.error(f"Error resetting player: {e}")

# ── Inventory ──
def get_inventory(user_id: int):
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(f"SELECT item_id, quantity FROM inventory WHERE user_id = {_ph()}", (user_id,))
                inv = {row[0]: row[1] for row in cur.fetchall()}
                return inv
    except Exception as e:
        logger.error(f"Error getting inventory: {e}")
        return {}

def add_item(user_id: int, item_id: str, quantity: int):
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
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
    except Exception as e:
        logger.error(f"Error adding item to inventory: {e}")

def remove_item(user_id: int, item_id: str, quantity: int):
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(f"UPDATE inventory SET quantity = quantity - {_ph()} WHERE user_id = {_ph()} AND item_id = {_ph()}", (quantity, user_id, item_id))
                cur.execute(f"DELETE FROM inventory WHERE quantity <= 0")
    except Exception as e:
        logger.error(f"Error removing item from inventory: {e}")
