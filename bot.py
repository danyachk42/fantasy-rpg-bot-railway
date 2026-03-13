#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fantasy RPG Bot — Мир Пепельного Солнца v2"""

import logging, random, os
from database import (init_db, create_player, get_player, update_player,
                      level_up_player, get_inventory, add_item, remove_item, reset_player)

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from telegram.error import TelegramError

logging.basicConfig(format='%(asctime)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# ══════════════════════════════════════════
# DATA
# ══════════════════════════════════════════

IMAGES = {
    'main_menu': 'images/main_menu.jpg',
    'class_warrior': 'images/class_warrior.jpg',
    'class_mage': 'images/class_mage.jpg',
    'class_archer': 'images/class_archer.jpg',
    'enemy_skeleton': 'images/enemy_skeleton.jpg',
    'enemy_dark_knight': 'images/enemy_dark_knight.jpg',
    'enemy_necromancer': 'images/enemy_necromancer.jpg',
    'enemy_dragon': 'images/enemy_dragon.jpg',
    'boss_lich_king': 'images/boss_lich_king.jpg',
    'location_forest': 'images/location_forest.jpg',
    'location_ruins': 'images/location_ruins.jpg',
    'location_castle': 'images/location_castle.jpg',
    'location_dungeon': 'images/location_dungeon.jpg',
    'battle_arena': 'images/battle_arena.jpg',
    'shop': 'images/shop.jpg',
    'rest': 'images/rest.jpg',
}

CLASSES = {
    'warrior': {'hp': 120, 'attack': 15, 'defense': 10, 'name': '⚔️ Воин',  'desc': 'много HP, крепкая защита'},
    'mage':    {'hp': 80,  'attack': 22, 'defense': 5,  'name': '🔮 Маг',   'desc': 'мощная атака, мало HP'},
    'archer':  {'hp': 100, 'attack': 18, 'defense': 8,  'name': '🏹 Лучник', 'desc': 'баланс урона и защиты'},
}

LOCATIONS = {
    'ruins':   {'name': '🏚️ Руины',        'min_lvl': 1,  'monsters': ['skeleton', 'zombie']},
    'forest':  {'name': '🌲 Проклятый лес', 'min_lvl': 3,  'monsters': ['shadow_wolf', 'bandit']},
    'castle':  {'name': '🏰 Замок Лича',    'min_lvl': 6,  'monsters': ['death_knight', 'necromancer']},
    'dungeon': {'name': '⛓️ Подземелье',    'min_lvl': 10, 'monsters': ['dragon', 'lich_king']},
}

MONSTERS = {
    'skeleton':     {'hp': 35,  'attack': 8,  'defense': 2,  'exp': 40,  'gold': (10, 20),  'name': '💀 Скелет-воин',      'image': 'enemy_skeleton'},
    'zombie':       {'hp': 45,  'attack': 10, 'defense': 3,  'exp': 50,  'gold': (12, 22),  'name': '🧟 Зомби',            'image': 'enemy_skeleton'},
    'shadow_wolf':  {'hp': 60,  'attack': 15, 'defense': 5,  'exp': 80,  'gold': (20, 35),  'name': '🐺 Волк-тень',        'image': 'enemy_dark_knight'},
    'bandit':       {'hp': 65,  'attack': 16, 'defense': 6,  'exp': 90,  'gold': (25, 40),  'name': '🗡️ Бандит',           'image': 'enemy_dark_knight'},
    'death_knight': {'hp': 100, 'attack': 20, 'defense': 8,  'exp': 150, 'gold': (40, 70),  'name': '⚔️ Рыцарь Смерти',   'image': 'enemy_dark_knight'},
    'necromancer':  {'hp': 85,  'attack': 22, 'defense': 6,  'exp': 160, 'gold': (45, 75),  'name': '🧙 Некромант',         'image': 'enemy_necromancer'},
    'dragon':       {'hp': 180, 'attack': 25, 'defense': 12, 'exp': 300, 'gold': (80, 150), 'name': '🐉 Дракон',            'image': 'enemy_dragon'},
    'lich_king':    {'hp': 350, 'attack': 30, 'defense': 15, 'exp': 1000,'gold': (250, 500),'name': '👑 Король-Лич Азатот', 'image': 'boss_lich_king'},
}

# ── Shop items ──
SHOP_ITEMS = {
    # Consumables
    'health_potion':  {'name': '🧪 Зелье здоровья',     'price': 30,  'type': 'consumable', 'desc': '+50 HP в бою'},
    'big_potion':     {'name': '🧪 Большое зелье',      'price': 80,  'type': 'consumable', 'desc': '+120 HP в бою'},
    'power_elixir':   {'name': '⚡ Эликсир силы',        'price': 60,  'type': 'consumable', 'desc': '+5 ATK на 1 бой'},
    # Weapons
    'iron_sword':     {'name': '🗡️ Железный меч',       'price': 100, 'type': 'weapon',     'desc': '+5 ATK',  'atk': 5, 'def': 0},
    'dark_blade':     {'name': '⚔️ Тёмный клинок',      'price': 300, 'type': 'weapon',     'desc': '+12 ATK', 'atk': 12, 'def': 0},
    'dragon_slayer':  {'name': '🔥 Убийца драконов',     'price': 800, 'type': 'weapon',     'desc': '+22 ATK', 'atk': 22, 'def': 0},
    # Armor
    'leather_armor':  {'name': '🛡 Кожаная броня',       'price': 80,  'type': 'armor',      'desc': '+4 DEF',  'atk': 0, 'def': 4},
    'chain_mail':     {'name': '🛡 Кольчуга',            'price': 250, 'type': 'armor',      'desc': '+10 DEF', 'atk': 0, 'def': 10},
    'shadow_plate':   {'name': '🛡 Теневая броня',       'price': 700, 'type': 'armor',      'desc': '+18 DEF', 'atk': 0, 'def': 18},
}

# ══════════════════════════════════════════
# HELPERS
# ══════════════════════════════════════════

def img(key):
    p = IMAGES.get(key)
    if p and os.path.exists(p):
        return p
    return None

def hp_bar(current, maximum, length=10):
    filled = max(0, int(max(0, current) / max(1, maximum) * length))
    return '▰' * filled + '▱' * (length - filled)

def get_equip_bonus(player):
    """Get total ATK/DEF bonus from equipped items."""
    atk_bonus = 0
    def_bonus = 0
    w = player.get('weapon', '') or ''
    a = player.get('armor', '') or ''
    if w in SHOP_ITEMS:
        atk_bonus += SHOP_ITEMS[w].get('atk', 0)
    if a in SHOP_ITEMS:
        def_bonus += SHOP_ITEMS[a].get('def', 0)
    return atk_bonus, def_bonus

def player_total_atk(player):
    ab, _ = get_equip_bonus(player)
    return player['attack'] + ab

def player_total_def(player):
    _, db = get_equip_bonus(player)
    return player['defense'] + db

def exp_needed(level):
    return 80 + level * 40

async def safe_delete(msg):
    try:
        await msg.delete()
    except TelegramError:
        try:
            await msg.edit_reply_markup(reply_markup=None)
        except TelegramError:
            pass

async def safe_edit(query, text, markup):
    try:
        await query.edit_message_text(text, parse_mode='HTML', reply_markup=markup)
    except TelegramError:
        try:
            await query.edit_message_caption(caption=text, parse_mode='HTML', reply_markup=markup)
        except TelegramError:
            try:
                await query.message.reply_text(text, parse_mode='HTML', reply_markup=markup)
            except TelegramError:
                pass

async def send_photo(chat, image_key, text, markup, old_msg=None):
    if old_msg:
        await safe_delete(old_msg)
    path = img(image_key)
    try:
        if path:
            with open(path, 'rb') as f:
                return await chat.send_photo(photo=f, caption=text, reply_markup=markup, parse_mode='HTML')
    except TelegramError as e:
        logger.error(f"Photo send error: {e}")
    return await chat.send_message(text=text, reply_markup=markup, parse_mode='HTML')

# ══════════════════════════════════════════
# MENUS
# ══════════════════════════════════════════

def menu_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⚔️ В бой!", callback_data="adventure")],
        [InlineKeyboardButton("🛒 Магазин", callback_data="shop"),
         InlineKeyboardButton("🏕️ Отдых", callback_data="rest")],
        [InlineKeyboardButton("📊 Стата", callback_data="stats"),
         InlineKeyboardButton("🎒 Инвентарь", callback_data="inventory")],
        [InlineKeyboardButton("❓ Помощь", callback_data="help")],
    ])

def after_battle_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⚔️ Ещё бой", callback_data="adventure")],
        [InlineKeyboardButton("🛒 Магазин", callback_data="shop"),
         InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
    ])

def battle_kb(has_potion=True, has_big_potion=False, has_elixir=False):
    row1 = [InlineKeyboardButton("⚔️ Атака", callback_data="act_attack"),
            InlineKeyboardButton("🛡 Защита", callback_data="act_defend")]
    row2 = []
    if has_potion:
        row2.append(InlineKeyboardButton("🧪 Зелье", callback_data="act_potion"))
    if has_big_potion:
        row2.append(InlineKeyboardButton("🧪 Большое", callback_data="act_big_potion"))
    if has_elixir:
        row2.append(InlineKeyboardButton("⚡ Эликсир", callback_data="act_elixir"))
    if not row2:
        row2.append(InlineKeyboardButton("🧪 Зелье", callback_data="act_potion"))
    row3 = [InlineKeyboardButton("🏃 Бежать", callback_data="act_flee")]
    return InlineKeyboardMarkup([row1, row2, row3])

def get_battle_kb(uid):
    inv = get_inventory(uid)
    return battle_kb(
        has_potion=inv.get('health_potion', 0) > 0,
        has_big_potion=inv.get('big_potion', 0) > 0,
        has_elixir=inv.get('power_elixir', 0) > 0,
    )

def menu_text(player):
    cls = CLASSES[player['class']]
    atk = player_total_atk(player)
    df = player_total_def(player)
    return (
        f"🌑 <b>Пепельное Солнце</b>\n\n"
        f"{cls['name']} <b>{player['username']}</b> · Ур. {player['level']}\n"
        f"❤️ {player['hp']}/{player['max_hp']}  ⚔️ {atk}  🛡 {df}\n"
        f"💰 {player['gold']}  🏆 {player['artifacts']}/3"
    )

# ══════════════════════════════════════════
# /start
# ══════════════════════════════════════════
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    player = get_player(user.id)
    context.user_data.clear()

    if player:
        await send_photo(update.message.chat, 'main_menu', menu_text(player), menu_kb())
    else:
        text = (
            f"🌑 <b>Пепельное Солнце</b>\n\n"
            f"Привет, <b>{user.first_name}</b>!\n\n"
            f"Мир погружён во тьму. Король-Лич Азатот\n"
            f"уничтожил всё живое. Ты — последняя надежда.\n\n"
            f"Выбери свой класс:"
        )
        await send_photo(update.message.chat, 'main_menu', text, InlineKeyboardMarkup([
            [InlineKeyboardButton("⚔️ Воин — танк", callback_data="class_warrior")],
            [InlineKeyboardButton("🔮 Маг — урон", callback_data="class_mage")],
            [InlineKeyboardButton("🏹 Лучник — баланс", callback_data="class_archer")],
        ]))

# ══════════════════════════════════════════
# Class selection
# ══════════════════════════════════════════
async def class_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user

    if get_player(user.id):
        player = get_player(user.id)
        await safe_edit(query, menu_text(player), menu_kb())
        return

    class_key = query.data.replace("class_", "")
    if class_key not in CLASSES:
        return
    cls = CLASSES[class_key]
    create_player(user.id, user.first_name, class_key, CLASSES)

    text = (
        f"✅ Ты теперь <b>{cls['name']}</b>!\n\n"
        f"❤️ {cls['hp']}  ⚔️ {cls['attack']}  🛡 {cls['defense']}\n\n"
        f"Собери 3 артефакта и победи Короля-Лича!"
    )
    await send_photo(query.message.chat, f'class_{class_key}', text, InlineKeyboardMarkup([
        [InlineKeyboardButton("⚔️ В бой!", callback_data="adventure")],
        [InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
    ]), old_msg=query.message)

# ══════════════════════════════════════════
# Main menu
# ══════════════════════════════════════════
async def main_menu_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data.clear()
    player = get_player(query.from_user.id)
    if not player:
        await safe_edit(query, "Нет персонажа. Жми /start", None)
        return
    await safe_edit(query, menu_text(player), menu_kb())

# ══════════════════════════════════════════
# Stats
# ══════════════════════════════════════════
async def stats_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    player = get_player(query.from_user.id)
    if not player:
        await safe_edit(query, "Нет персонажа. Жми /start", None)
        return

    cls = CLASSES[player['class']]
    atk = player_total_atk(player)
    df = player_total_def(player)
    ab, db = get_equip_bonus(player)
    exp_need = exp_needed(player['level'])

    weapon_name = SHOP_ITEMS[player.get('weapon','')]['name'] if player.get('weapon','') in SHOP_ITEMS else '—'
    armor_name = SHOP_ITEMS[player.get('armor','')]['name'] if player.get('armor','') in SHOP_ITEMS else '—'

    text = (
        f"📊 <b>{cls['name']} {player['username']}</b>\n\n"
        f"Уровень: {player['level']}  ({player['exp']}/{exp_need} XP)\n"
        f"❤️ HP: {player['hp']}/{player['max_hp']}  {hp_bar(player['hp'], player['max_hp'])}\n"
        f"⚔️ Атака: {player['attack']}"
        + (f" <i>+{ab}</i>" if ab else "") + "\n"
        f"🛡 Защита: {player['defense']}"
        + (f" <i>+{db}</i>" if db else "") + "\n\n"
        f"🗡️ Оружие: {weapon_name}\n"
        f"🛡 Броня: {armor_name}\n\n"
        f"💰 Золото: {player['gold']}\n"
        f"🏆 Артефакты: {player['artifacts']}/3"
    )
    await safe_edit(query, text, InlineKeyboardMarkup([
        [InlineKeyboardButton("⚔️ В бой!", callback_data="adventure"),
         InlineKeyboardButton("🛒 Магазин", callback_data="shop")],
        [InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
    ]))

# ══════════════════════════════════════════
# Inventory
# ══════════════════════════════════════════
async def inventory_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    player = get_player(query.from_user.id)
    if not player:
        await safe_edit(query, "Нет персонажа. Жми /start", None)
        return

    inv = get_inventory(query.from_user.id)
    lines = []
    for item_id, qty in inv.items():
        si = SHOP_ITEMS.get(item_id)
        if si:
            lines.append(f"{si['name']} x{qty}")
        else:
            lines.append(f"{item_id} x{qty}")

    items_text = "\n".join(lines) if lines else "Пусто 🤷"
    text = f"🎒 <b>Инвентарь</b>\n\n{items_text}"
    await safe_edit(query, text, InlineKeyboardMarkup([
        [InlineKeyboardButton("🛒 Магазин", callback_data="shop")],
        [InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
    ]))

# ══════════════════════════════════════════
# Shop
# ══════════════════════════════════════════
async def shop_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    player = get_player(query.from_user.id)
    if not player:
        await safe_edit(query, "Нет персонажа. Жми /start", None)
        return

    text = (
        f"🛒 <b>Магазин</b>\n"
        f"💰 У тебя: {player['gold']} золота\n\n"
        f"<b>Расходники:</b>\n"
        f"🧪 Зелье здоровья — 30 💰\n"
        f"🧪 Большое зелье — 80 💰\n"
        f"⚡ Эликсир силы — 60 💰\n\n"
        f"<b>Оружие:</b>\n"
        f"🗡️ Железный меч — 100 💰 (+5 ATK)\n"
        f"⚔️ Тёмный клинок — 300 💰 (+12 ATK)\n"
        f"🔥 Убийца драконов — 800 💰 (+22 ATK)\n\n"
        f"<b>Броня:</b>\n"
        f"🛡 Кожаная броня — 80 💰 (+4 DEF)\n"
        f"🛡 Кольчуга — 250 💰 (+10 DEF)\n"
        f"🛡 Теневая броня — 700 💰 (+18 DEF)"
    )
    buttons = [
        [InlineKeyboardButton("🧪 Зелье 30💰", callback_data="buy_health_potion"),
         InlineKeyboardButton("🧪 Большое 80💰", callback_data="buy_big_potion")],
        [InlineKeyboardButton("⚡ Эликсир 60💰", callback_data="buy_power_elixir")],
        [InlineKeyboardButton("🗡️ Меч 100💰", callback_data="buy_iron_sword"),
         InlineKeyboardButton("⚔️ Клинок 300💰", callback_data="buy_dark_blade")],
        [InlineKeyboardButton("🔥 Убийца 800💰", callback_data="buy_dragon_slayer")],
        [InlineKeyboardButton("🛡 Кожа 80💰", callback_data="buy_leather_armor"),
         InlineKeyboardButton("🛡 Кольч. 250💰", callback_data="buy_chain_mail")],
        [InlineKeyboardButton("🛡 Тень 700💰", callback_data="buy_shadow_plate")],
        [InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
    ]
    await safe_edit(query, text, InlineKeyboardMarkup(buttons))

async def buy_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    uid = query.from_user.id
    player = get_player(uid)
    if not player:
        await query.answer("Нет персонажа!", show_alert=True)
        return

    item_id = query.data.replace("buy_", "")
    item = SHOP_ITEMS.get(item_id)
    if not item:
        await query.answer("Предмет не найден!", show_alert=True)
        return

    if player['gold'] < item['price']:
        await query.answer(f"❌ Не хватает золота! Нужно {item['price']} 💰", show_alert=True)
        return

    # Buy logic
    new_gold = player['gold'] - item['price']

    if item['type'] == 'consumable':
        add_item(uid, item_id, 1)
        update_player(uid, gold=new_gold)
        await query.answer(f"✅ Купил {item['name']}!", show_alert=True)

    elif item['type'] == 'weapon':
        old_weapon = player.get('weapon', '') or ''
        if old_weapon == item_id:
            await query.answer("⚠️ Уже экипировано!", show_alert=True)
            return
        update_player(uid, gold=new_gold, weapon=item_id)
        await query.answer(f"✅ Экипировал {item['name']}!", show_alert=True)

    elif item['type'] == 'armor':
        old_armor = player.get('armor', '') or ''
        if old_armor == item_id:
            await query.answer("⚠️ Уже экипировано!", show_alert=True)
            return
        update_player(uid, gold=new_gold, armor=item_id)
        await query.answer(f"✅ Экипировал {item['name']}!", show_alert=True)

    # Refresh shop
    player = get_player(uid)
    text = (
        f"🛒 <b>Магазин</b>\n"
        f"💰 У тебя: {player['gold']} золота\n\n"
        f"<b>Расходники:</b>\n"
        f"🧪 Зелье здоровья — 30 💰\n"
        f"🧪 Большое зелье — 80 💰\n"
        f"⚡ Эликсир силы — 60 💰\n\n"
        f"<b>Оружие:</b>\n"
        f"🗡️ Железный меч — 100 💰 (+5 ATK)\n"
        f"⚔️ Тёмный клинок — 300 💰 (+12 ATK)\n"
        f"🔥 Убийца драконов — 800 💰 (+22 ATK)\n\n"
        f"<b>Броня:</b>\n"
        f"🛡 Кожаная броня — 80 💰 (+4 DEF)\n"
        f"🛡 Кольчуга — 250 💰 (+10 DEF)\n"
        f"🛡 Теневая броня — 700 💰 (+18 DEF)"
    )
    buttons = [
        [InlineKeyboardButton("🧪 Зелье 30💰", callback_data="buy_health_potion"),
         InlineKeyboardButton("🧪 Большое 80💰", callback_data="buy_big_potion")],
        [InlineKeyboardButton("⚡ Эликсир 60💰", callback_data="buy_power_elixir")],
        [InlineKeyboardButton("🗡️ Меч 100💰", callback_data="buy_iron_sword"),
         InlineKeyboardButton("⚔️ Клинок 300💰", callback_data="buy_dark_blade")],
        [InlineKeyboardButton("🔥 Убийца 800💰", callback_data="buy_dragon_slayer")],
        [InlineKeyboardButton("🛡 Кожа 80💰", callback_data="buy_leather_armor"),
         InlineKeyboardButton("🛡 Кольч. 250💰", callback_data="buy_chain_mail")],
        [InlineKeyboardButton("🛡 Тень 700💰", callback_data="buy_shadow_plate")],
        [InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
    ]
    try:
        await query.edit_message_text(text, parse_mode='HTML', reply_markup=InlineKeyboardMarkup(buttons))
    except TelegramError:
        pass

# ══════════════════════════════════════════
# Rest (heal)
# ══════════════════════════════════════════
async def rest_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = query.from_user.id
    player = get_player(uid)
    if not player:
        await safe_edit(query, "Нет персонажа. Жми /start", None)
        return

    cost = 10 * player['level']
    if player['hp'] >= player['max_hp']:
        await query.answer("❤️ HP уже полное!", show_alert=True)
        return

    if player['gold'] < cost:
        await query.answer(f"❌ Нужно {cost} 💰 для отдыха!", show_alert=True)
        return

    update_player(uid, hp=player['max_hp'], gold=player['gold'] - cost)
    player = get_player(uid)
    text = (
        f"🏕️ <b>Отдых</b>\n\n"
        f"Ты отдохнул у костра и восстановил HP!\n"
        f"❤️ {player['hp']}/{player['max_hp']}  {hp_bar(player['hp'], player['max_hp'])}\n"
        f"💰 −{cost} золота"
    )
    await safe_edit(query, text, InlineKeyboardMarkup([
        [InlineKeyboardButton("⚔️ В бой!", callback_data="adventure")],
        [InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
    ]))

# ══════════════════════════════════════════
# Adventure — location select
# ══════════════════════════════════════════
async def adventure_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    player = get_player(query.from_user.id)
    if not player:
        await safe_edit(query, "Нет персонажа. Жми /start", None)
        return
    context.user_data.pop('battle', None)

    lvl = player['level']
    buttons = []
    for loc_id, loc in LOCATIONS.items():
        if lvl >= loc['min_lvl']:
            buttons.append([InlineKeyboardButton(f"{loc['name']}", callback_data=f"loc_{loc_id}")])
        else:
            buttons.append([InlineKeyboardButton(f"{loc['name']} 🔒 ур.{loc['min_lvl']}", callback_data=f"locked_{loc_id}")])
    buttons.append([InlineKeyboardButton("↩️ Меню", callback_data="main_menu")])

    text = (
        f"🗺 <b>Куда идём?</b>\n\n"
        f"Ур. {lvl}  ❤️ {player['hp']}/{player['max_hp']}  💰 {player['gold']}"
    )
    await safe_edit(query, text, InlineKeyboardMarkup(buttons))

async def locked_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    loc_id = query.data.replace("locked_", "")
    loc = LOCATIONS.get(loc_id)
    if loc:
        await query.answer(f"🔒 Нужен уровень {loc['min_lvl']}!", show_alert=True)
    else:
        await query.answer("🔒 Заблокировано!", show_alert=True)

# ══════════════════════════════════════════
# Battle start
# ══════════════════════════════════════════
async def location_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = query.from_user.id
    player = get_player(uid)
    if not player:
        await safe_edit(query, "Нет персонажа. Жми /start", None)
        return

    loc_id = query.data.replace("loc_", "")
    loc = LOCATIONS.get(loc_id)
    if not loc:
        return

    if player['level'] < loc['min_lvl']:
        await query.answer(f"🔒 Нужен уровень {loc['min_lvl']}!", show_alert=True)
        return

    m_key = random.choice(loc['monsters'])
    m = MONSTERS[m_key]

    battle = {
        'monster_key': m_key,
        'monster_hp': m['hp'],
        'monster_max_hp': m['hp'],
        'player_hp': player['hp'],
        'player_max_hp': player['max_hp'],
        'location': loc_id,
        'power_buff': 0,
    }
    context.user_data['battle'] = battle

    atk = player_total_atk(player)
    df = player_total_def(player)
    text = (
        f"⚔️ <b>{m['name']}</b> появился!\n\n"
        f"👹 Враг: {m['hp']}/{m['hp']}  {hp_bar(m['hp'], m['hp'])}\n"
        f"❤️ Ты: {player['hp']}/{player['max_hp']}  {hp_bar(player['hp'], player['max_hp'])}\n\n"
        f"⚔️ {atk}  🛡 {df}"
    )
    await send_photo(query.message.chat, m['image'], text, get_battle_kb(uid), old_msg=query.message)

# ══════════════════════════════════════════
# Battle actions
# ══════════════════════════════════════════
async def battle_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    uid = query.from_user.id
    player = get_player(uid)
    battle = context.user_data.get('battle')

    if not player or not battle:
        await safe_edit(query, "⚠️ Бой не найден. Жми /start", InlineKeyboardMarkup([
            [InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
        ]))
        return

    m = MONSTERS[battle['monster_key']]
    action = query.data.replace("act_", "")
    log = ""

    p_atk = player_total_atk(player) + battle.get('power_buff', 0)
    p_def = player_total_def(player)

    # ── Player turn ──
    if action == 'attack':
        crit = random.random() < 0.15
        dmg = max(1, p_atk - m['defense'] + random.randint(-2, 4))
        if crit:
            dmg = int(dmg * 1.8)
            log += f"💥 <b>КРИТ!</b> ты нанёс <b>{dmg}</b> урона\n"
        else:
            log += f"⚔️ Ты нанёс <b>{dmg}</b> урона\n"
        battle['monster_hp'] -= dmg

    elif action == 'defend':
        reduced_def = p_def + 5
        monster_dmg = max(1, m['attack'] - reduced_def + random.randint(-1, 2))
        battle['player_hp'] -= monster_dmg
        log += f"🛡 Защита! −{monster_dmg} HP\n"
        # Skip normal monster turn
        battle['player_hp'] = max(0, battle['player_hp'])

    elif action == 'potion':
        inv = get_inventory(uid)
        if inv.get('health_potion', 0) > 0:
            heal = 50
            battle['player_hp'] = min(battle['player_hp'] + heal, battle['player_max_hp'])
            remove_item(uid, 'health_potion', 1)
            log += f"🧪 +{heal} HP!\n"
        else:
            log += "🧪 Нет зелий!\n"

    elif action == 'big_potion':
        inv = get_inventory(uid)
        if inv.get('big_potion', 0) > 0:
            heal = 120
            battle['player_hp'] = min(battle['player_hp'] + heal, battle['player_max_hp'])
            remove_item(uid, 'big_potion', 1)
            log += f"🧪 +{heal} HP!\n"
        else:
            log += "🧪 Нет больших зелий!\n"

    elif action == 'elixir':
        inv = get_inventory(uid)
        if inv.get('power_elixir', 0) > 0:
            battle['power_buff'] = battle.get('power_buff', 0) + 5
            remove_item(uid, 'power_elixir', 1)
            log += f"⚡ +5 к атаке в этом бою!\n"
        else:
            log += "⚡ Нет эликсиров!\n"

    elif action == 'flee':
        if random.random() < 0.4:
            update_player(uid, hp=max(1, battle['player_hp']))
            context.user_data.pop('battle', None)
            await safe_edit(query, "🏃 Ты сбежал!", after_battle_kb())
            return
        else:
            monster_dmg = max(1, m['attack'] - p_def + random.randint(0, 3))
            battle['player_hp'] -= monster_dmg
            log += f"❌ Не сбежал! −{monster_dmg} HP\n"

    # ── Monster turn (if not defend — defend already includes monster attack) ──
    if action not in ('defend', 'flee') and battle['monster_hp'] > 0:
        dodge = random.random() < 0.1
        if dodge:
            log += f"💨 Ты уклонился от атаки!\n"
        else:
            monster_dmg = max(1, m['attack'] - p_def + random.randint(-2, 3))
            battle['player_hp'] -= monster_dmg
            log += f"👹 {m['name']} −{monster_dmg} HP\n"

    # ── Death ──
    if battle['player_hp'] <= 0:
        # Lose 10% gold on death
        lost_gold = max(0, player['gold'] // 10)
        update_player(uid, hp=player['max_hp'], gold=player['gold'] - lost_gold)
        context.user_data.pop('battle', None)
        text = f"{log}\n💀 <b>Ты погиб!</b>\nHP восстановлено."
        if lost_gold > 0:
            text += f"\n💰 Потеряно {lost_gold} золота..."
        await safe_edit(query, text, after_battle_kb())
        return

    # ── Victory ──
    if battle['monster_hp'] <= 0:
        gold = random.randint(*m['gold'])
        exp = m['exp']

        # Bonus gold for overkill
        bonus_gold = 0
        if battle['player_hp'] > battle['player_max_hp'] * 0.8:
            bonus_gold = gold // 4
            gold += bonus_gold

        drop_text = ""
        # Drop chance: potion 25%, big potion 10% (from strong monsters)
        if random.random() < 0.25:
            add_item(uid, 'health_potion', 1)
            drop_text += "\n🧪 Выпало зелье здоровья!"
        if m['exp'] >= 100 and random.random() < 0.1:
            add_item(uid, 'big_potion', 1)
            drop_text += "\n🧪 Выпало большое зелье!"

        # Artifact drop from bosses
        artifact_text = ""
        if battle['monster_key'] == 'lich_king' and player['artifacts'] < 3:
            update_player(uid, artifacts=player['artifacts'] + 1)
            artifact_text = f"\n\n🏆 <b>АРТЕФАКТ НАЙДЕН!</b> ({player['artifacts']+1}/3)"
            if player['artifacts'] + 1 >= 3:
                artifact_text += "\n\n🎉🎉🎉 <b>ВСЕ АРТЕФАКТЫ СОБРАНЫ!</b>\nТы спас мир от тьмы!"

        update_player(uid, hp=battle['player_hp'], gold=player['gold'] + gold, exp=player['exp'] + exp)

        lvl_text = ""
        while level_up_player(uid):
            p = get_player(uid)
            lvl_text += f"\n🎉 <b>УРОВЕНЬ {p['level']}!</b> Стата улучшена!"

        context.user_data.pop('battle', None)
        text = (
            f"{log}\n🏆 <b>Победа!</b>\n"
            f"+{exp} XP  +{gold} 💰"
        )
        if bonus_gold:
            text += f" (бонус +{bonus_gold})"
        text += f"{drop_text}{lvl_text}{artifact_text}"
        await safe_edit(query, text, after_battle_kb())
        return

    # ── Battle continues ──
    mhp = max(0, battle['monster_hp'])
    php = max(0, battle['player_hp'])
    text = (
        f"{log}\n"
        f"👹 {m['name']}: {mhp}/{battle['monster_max_hp']}  {hp_bar(mhp, battle['monster_max_hp'])}\n"
        f"❤️ Ты: {php}/{battle['player_max_hp']}  {hp_bar(php, battle['player_max_hp'])}"
    )
    await safe_edit(query, text, get_battle_kb(uid))

# ══════════════════════════════════════════
# Help
# ══════════════════════════════════════════
async def help_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    text = (
        "❓ <b>Помощь</b>\n\n"
        "🎯 <b>Цель:</b> собери 3 артефакта, победив\n"
        "Короля-Лича в Подземелье\n\n"
        "⚔️ В бой — выбираешь локацию\n"
        "🛒 Магазин — покупай зелья, оружие, броню\n"
        "🏕️ Отдых — восстанови HP за золото\n"
        "📊 Стата — характеристики\n"
        "🎒 Инвентарь — твои предметы\n\n"
        "💡 Критический удар — 15% шанс\n"
        "💡 Уклонение — 10% шанс\n"
        "💡 При смерти теряешь 10% золота\n\n"
        "/reset — сбросить прогресс"
    )
    await safe_edit(query, text, InlineKeyboardMarkup([
        [InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
    ]))

# ══════════════════════════════════════════
# /reset
# ══════════════════════════════════════════
async def reset_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.message.from_user.id
    context.user_data.clear()
    player = get_player(uid)
    if player:
        reset_player(uid)
        await update.message.reply_text("🔄 Прогресс сброшен. Жми /start")
    else:
        await update.message.reply_text("Нет персонажа. Жми /start")

# ══════════════════════════════════════════
# Catch-all
# ══════════════════════════════════════════
async def unknown_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("⚠️ Кнопка устарела, жми /start", show_alert=False)

# ══════════════════════════════════════════
# Main
# ══════════════════════════════════════════
def main():
    init_db()
    token = os.environ.get("BOT_TOKEN")
    if not token:
        logger.error("BOT_TOKEN not set!")
        exit(1)

    app = Application.builder().token(token).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset_cmd))

    app.add_handler(CallbackQueryHandler(class_selection, pattern=r"^class_"))
    app.add_handler(CallbackQueryHandler(stats_cb, pattern=r"^stats$"))
    app.add_handler(CallbackQueryHandler(inventory_cb, pattern=r"^inventory$"))
    app.add_handler(CallbackQueryHandler(adventure_cb, pattern=r"^adventure$"))
    app.add_handler(CallbackQueryHandler(locked_cb, pattern=r"^locked_"))
    app.add_handler(CallbackQueryHandler(location_cb, pattern=r"^loc_"))
    app.add_handler(CallbackQueryHandler(battle_cb, pattern=r"^act_"))
    app.add_handler(CallbackQueryHandler(main_menu_cb, pattern=r"^main_menu$"))
    app.add_handler(CallbackQueryHandler(help_cb, pattern=r"^help$"))
    app.add_handler(CallbackQueryHandler(shop_cb, pattern=r"^shop$"))
    app.add_handler(CallbackQueryHandler(buy_cb, pattern=r"^buy_"))
    app.add_handler(CallbackQueryHandler(rest_cb, pattern=r"^rest$"))

    app.add_handler(CallbackQueryHandler(unknown_cb))

    logger.info("Bot started!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
