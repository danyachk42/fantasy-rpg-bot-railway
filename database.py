import sqlite3

DB_NAME = "fantasy_rpg.db"

def init_db():
    """Initialize the database."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Create players table
    cursor.execute("""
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
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Create inventory table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            user_id INTEGER,
            item_id TEXT,
            quantity INTEGER,
            PRIMARY KEY (user_id, item_id),
            FOREIGN KEY (user_id) REFERENCES players (user_id)
        )
    """)
    
    conn.commit()
    conn.close()

def create_player(user_id: int, username: str, selected_class: str, classes: dict):
    """Create a new player."""
    
    class_info = classes[selected_class]
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO players (user_id, username, class, hp, max_hp, attack, defense) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (user_id, username, selected_class, class_info["hp"], class_info["hp"], class_info["attack"], class_info["defense"])
    )
    conn.commit()
    conn.close()

def get_player(user_id: int):
    """Get player data."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM players WHERE user_id = ?", (user_id,))
    player = cursor.fetchone()
    conn.close()
    return player

def update_player(user_id: int, **kwargs):
    """Update player data."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    fields = ", ".join([f"{key} = ?" for key in kwargs])
    values = list(kwargs.values()) + [user_id]
    cursor.execute(f"UPDATE players SET {fields} WHERE user_id = ?", values)
    conn.commit()
    conn.close()

def level_up_player(user_id: int):
    """Level up a player."""
    player = get_player(user_id)
    exp_needed = 100 * player["level"]
    if player["exp"] >= exp_needed:
        new_level = player["level"] + 1
        new_max_hp = player["max_hp"] + 20
        new_attack = player["attack"] + 3
        new_defense = player["defense"] + 2
        update_player(
            user_id,
            level=new_level,
            exp=player["exp"] - exp_needed,
            max_hp=new_max_hp,
            attack=new_attack,
            defense=new_defense,
        )
        return True
    return False

def get_inventory(user_id: int):
    """Get player inventory."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT item_id, quantity FROM inventory WHERE user_id = ?", (user_id,))
    inventory = {item_id: quantity for item_id, quantity in cursor.fetchall()}
    conn.close()
    return inventory

def add_item(user_id: int, item_id: str, quantity: int):
    """Add an item to the inventory."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR REPLACE INTO inventory (user_id, item_id, quantity) VALUES (?, ?, COALESCE((SELECT quantity FROM inventory WHERE user_id = ? AND item_id = ?), 0) + ?)",
        (user_id, item_id, user_id, item_id, quantity)
    )
    conn.commit()
    conn.close()

def remove_item(user_id: int, item_id: str, quantity: int):
    """Remove an item from the inventory."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE inventory SET quantity = quantity - ? WHERE user_id = ? AND item_id = ?",
        (quantity, user_id, item_id)
    )
    cursor.execute("DELETE FROM inventory WHERE quantity <= 0")
    conn.commit()
    conn.close()

def reset_player(user_id: int):
    """Reset player progress."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM players WHERE user_id = ?", (user_id,))
    cursor.execute("DELETE FROM inventory WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()
