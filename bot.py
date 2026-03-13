#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fantasy RPG Bot — Мир Пепельного Солнца v3"""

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
    'warrior': {
        'hp': 130, 'attack': 14, 'defense': 12,
        'name': '⚔️ Воин', 'desc': 'Танк. Много HP и защиты.',
        'ability': '🔰 Удар щитом',
        'ability_desc': 'Оглушает врага (враг пропускает ход) и наносит 80% урона',
        'ability_cd': 3,
    },
    'mage': {
        'hp': 85, 'attack': 22, 'defense': 5,
        'name': '🔮 Маг', 'desc': 'Нукер. Огромный урон.',
        'ability': '🔥 Огненный шар',
        'ability_desc': 'Наносит 200% урона, игнорируя защиту врага',
        'ability_cd': 4,
    },
    'archer': {
        'hp': 105, 'attack': 17, 'defense': 8,
        'name': '🏹 Лучник', 'desc': 'Баланс. Крит и уклонение.',
        'ability': '🎯 Точный выстрел',
        'ability_desc': 'Гарантированный крит (x2.5 урон)',
        'ability_cd': 3,
    },
}

LOCATIONS = {
    'ruins':   {'name': '🏚️ Руины',        'min_lvl': 1,  'monsters': ['skeleton', 'zombie']},
    'forest':  {'name': '🌲 Проклятый лес', 'min_lvl': 3,  'monsters': ['shadow_wolf', 'bandit']},
    'castle':  {'name': '🏰 Замок Лича',    'min_lvl': 6,  'monsters': ['death_knight', 'necromancer']},
    'dungeon': {'name': '⛓️ Подземелье',    'min_lvl': 10, 'monsters': ['dragon', 'lich_king']},
}

MONSTERS = {
    'skeleton':     {'hp': 40,  'attack': 12, 'defense': 3,  'exp': 40,  'gold': (10, 20),  'name': '💀 Скелет-воин',      'image': 'enemy_skeleton'},
    'zombie':       {'hp': 55,  'attack': 14, 'defense': 4,  'exp': 50,  'gold': (12, 22),  'name': '🧟 Зомби',            'image': 'enemy_skeleton'},
    'shadow_wolf':  {'hp': 70,  'attack': 20, 'defense': 6,  'exp': 80,  'gold': (20, 35),  'name': '🐺 Волк-тень',        'image': 'enemy_dark_knight'},
    'bandit':       {'hp': 75,  'attack': 22, 'defense': 7,  'exp': 90,  'gold': (25, 40),  'name': '🗡️ Бандит',           'image': 'enemy_dark_knight'},
    'death_knight': {'hp': 120, 'attack': 28, 'defense': 10, 'exp': 150, 'gold': (40, 70),  'name': '⚔️ Рыцарь Смерти',   'image': 'enemy_dark_knight'},
    'necromancer':  {'hp': 100, 'attack': 30, 'defense': 7,  'exp': 160, 'gold': (45, 75),  'name': '🧙 Некромант',         'image': 'enemy_necromancer'},
    'dragon':       {'hp': 200, 'attack': 35, 'defense': 14, 'exp': 300, 'gold': (80, 150), 'name': '🐉 Дракон',            'image': 'enemy_dragon'},
    'lich_king':    {'hp': 400, 'attack': 40, 'defense': 18, 'exp': 1000,'gold': (250, 500),'name': '👑 Король-Лич Азатот', 'image': 'boss_lich_king'},
}

# ── Shop items ──
SHOP_ITEMS = {
    'health_potion':  {'name': '🧪 Зелье здоровья',     'price': 30,  'type': 'consumable', 'desc': '+50 HP'},
    'big_potion':     {'name': '🧪 Большое зелье',      'price': 80,  'type': 'consumable', 'desc': '+120 HP'},
    'power_elixir':   {'name': '⚡ Эликсир силы',        'price': 60,  'type': 'consumable', 'desc': '+5 ATK на бой'},
    'iron_sword':     {'name': '🗡️ Железный меч',       'price': 100, 'type': 'weapon',     'desc': '+5 ATK',  'atk': 5, 'def': 0},
    'dark_blade':     {'name': '⚔️ Тёмный клинок',      'price': 300, 'type': 'weapon',     'desc': '+12 ATK', 'atk': 12, 'def': 0},
    'dragon_slayer':  {'name': '🔥 Убийца драконов',     'price': 800, 'type': 'weapon',     'desc': '+22 ATK', 'atk': 22, 'def': 0},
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

async def send_photo_msg(chat, image_key, text, markup):
    """Send a new message with photo. Returns the sent message."""
    path = img(image_key)
    try:
        if path:
            with open(path, 'rb') as f:
                return await chat.send_photo(photo=f, caption=text, reply_markup=markup, parse_mode='HTML')
    except TelegramError as e:
        logger.error(f"Photo send error: {e}")
    return await chat.send_message(text=text, reply_markup=markup, parse_mode='HTML')

def set_active(context, msg):
    """Track the active message ID so old buttons are blocked."""
    context.user_data['active_msg'] = msg.message_id

def is_active(context, query):
    """Check if this callback comes from the currently active message."""
    active = context.user_data.get('active_msg')
    if active is None:
        return True
    return query.message.message_id == active

async def transition(context, query, image_key, text, markup):
    """Delete old message, send new photo message, track as active."""
    await safe_delete(query.message)
    msg = await send_photo_msg(query.message.chat, image_key, text, markup)
    set_active(context, msg)
    return msg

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
        [InlineKeyboardButton("🏕️ Отдых", callback_data="rest"),
         InlineKeyboardButton("🛒 Магазин", callback_data="shop")],
        [InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
    ])

def battle_kb(battle, uid):
    inv = get_inventory(uid)
    cls = battle.get('player_class', 'warrior')
    cd = battle.get('ability_cd', 0)
    cls_info = CLASSES[cls]

    row1 = [InlineKeyboardButton("⚔️ Атака", callback_data="act_attack"),
            InlineKeyboardButton("🛡 Защита", callback_data="act_defend")]

    # Ability button
    if cd <= 0:
        row1.append(InlineKeyboardButton(cls_info['ability'].split(' ')[0], callback_data="act_ability"))
    else:
        row1.append(InlineKeyboardButton(f"⏳ {cd}", callback_data="act_ability_cd"))

    row2 = []
    if inv.get('health_potion', 0) > 0:
        row2.append(InlineKeyboardButton(f"🧪 Зелье ({inv['health_potion']})", callback_data="act_potion"))
    if inv.get('big_potion', 0) > 0:
        row2.append(InlineKeyboardButton(f"🧪 Большое ({inv['big_potion']})", callback_data="act_big_potion"))
    if inv.get('power_elixir', 0) > 0:
        row2.append(InlineKeyboardButton(f"⚡ Сила ({inv['power_elixir']})", callback_data="act_elixir"))

    row3 = [InlineKeyboardButton("🏃 Сбежать", callback_data="act_flee")]

    rows = [row1]
    if row2:
        rows.append(row2)
    rows.append(row3)
    return InlineKeyboardMarkup(rows)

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
        msg = await send_photo_msg(update.message.chat, 'main_menu', menu_text(player), menu_kb())
        set_active(context, msg)
    else:
        text = (
            f"🌑 <b>Пепельное Солнце</b>\n\n"
            f"Привет, <b>{user.first_name}</b>!\n\n"
            f"Мир погружён во тьму. Король-Лич Азатот\n"
            f"уничтожил всё живое. Ты — последняя надежда.\n\n"
            f"Выбери свой класс:"
        )
        msg = await send_photo_msg(update.message.chat, 'main_menu', text, InlineKeyboardMarkup([
            [InlineKeyboardButton("⚔️ Воин — танк, защита", callback_data="class_warrior")],
            [InlineKeyboardButton("🔮 Маг — огромный урон", callback_data="class_mage")],
            [InlineKeyboardButton("🏹 Лучник — криты", callback_data="class_archer")],
        ]))
        set_active(context, msg)

# ══════════════════════════════════════════
# GUARD — block old buttons
# ══════════════════════════════════════════
async def guard(update, context):
    """Returns True if the callback is from an old message and should be blocked."""
    query = update.callback_query
    if not is_active(context, query):
        await query.answer("⚠️ Кнопка устарела", show_alert=False)
        # Try to remove old buttons
        try:
            await query.edit_reply_markup(reply_markup=None)
        except TelegramError:
            pass
        return True
    return False

# ══════════════════════════════════════════
# Class selection
# ══════════════════════════════════════════
async def class_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if await guard(update, context):
        return
    await query.answer()
    user = query.from_user

    if get_player(user.id):
        player = get_player(user.id)
        await transition(context, query, 'main_menu', menu_text(player), menu_kb())
        return

    class_key = query.data.replace("class_", "")
    if class_key not in CLASSES:
        return
    cls = CLASSES[class_key]
    create_player(user.id, user.first_name, class_key, CLASSES)

    text = (
        f"✅ Ты теперь <b>{cls['name']}</b>!\n\n"
        f"❤️ {cls['hp']}  ⚔️ {cls['attack']}  🛡 {cls['defense']}\n"
        f"{cls['ability']} — {cls['ability_desc']}\n\n"
        f"Собери 3 артефакта и победи Короля-Лича!"
    )
    await transition(context, query, f'class_{class_key}', text, InlineKeyboardMarkup([
        [InlineKeyboardButton("⚔️ В бой!", callback_data="adventure")],
        [InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
    ]))

# ══════════════════════════════════════════
# Main menu
# ══════════════════════════════════════════
async def main_menu_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if await guard(update, context):
        return
    await query.answer()
    context.user_data.pop('battle', None)
    player = get_player(query.from_user.id)
    if not player:
        await safe_edit(query, "Нет персонажа. Жми /start", None)
        return
    await transition(context, query, 'main_menu', menu_text(player), menu_kb())

# ══════════════════════════════════════════
# Stats
# ══════════════════════════════════════════
async def stats_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if await guard(update, context):
        return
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
        f"❤️ {player['hp']}/{player['max_hp']}  {hp_bar(player['hp'], player['max_hp'])}\n"
        f"⚔️ Атака: {player['attack']}"
        + (f" <i>+{ab}</i>" if ab else "") + "\n"
        f"🛡 Защита: {player['defense']}"
        + (f" <i>+{db}</i>" if db else "") + "\n\n"
        f"🗡️ Оружие: {weapon_name}\n"
        f"🛡 Броня: {armor_name}\n\n"
        f"💰 Золото: {player['gold']}\n"
        f"🏆 Артефакты: {player['artifacts']}/3\n\n"
        f"<b>Способность:</b> {cls['ability']}\n"
        f"{cls['ability_desc']}"
    )
    await safe_edit(query, text, InlineKeyboardMarkup([
        [InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
    ]))

# ══════════════════════════════════════════
# Inventory
# ══════════════════════════════════════════
async def inventory_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if await guard(update, context):
        return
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
def shop_text(player):
    return (
        f"🛒 <b>Магазин</b>  💰 {player['gold']}\n\n"
        f"<b>Расходники:</b>\n"
        f"🧪 Зелье — 30💰 (+50 HP)\n"
        f"🧪 Большое — 80💰 (+120 HP)\n"
        f"⚡ Эликсир — 60💰 (+5 ATK)\n\n"
        f"<b>Оружие:</b>\n"
        f"🗡️ Меч — 100💰 (+5 ATK)\n"
        f"⚔️ Клинок — 300💰 (+12 ATK)\n"
        f"🔥 Убийца — 800💰 (+22 ATK)\n\n"
        f"<b>Броня:</b>\n"
        f"🛡 Кожа — 80💰 (+4 DEF)\n"
        f"🛡 Кольч. — 250💰 (+10 DEF)\n"
        f"🛡 Тень — 700💰 (+18 DEF)"
    )

def shop_buttons():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🧪 30💰", callback_data="buy_health_potion"),
         InlineKeyboardButton("🧪 80💰", callback_data="buy_big_potion"),
         InlineKeyboardButton("⚡ 60💰", callback_data="buy_power_elixir")],
        [InlineKeyboardButton("🗡️ 100💰", callback_data="buy_iron_sword"),
         InlineKeyboardButton("⚔️ 300💰", callback_data="buy_dark_blade"),
         InlineKeyboardButton("🔥 800💰", callback_data="buy_dragon_slayer")],
        [InlineKeyboardButton("🛡 80💰", callback_data="buy_leather_armor"),
         InlineKeyboardButton("🛡 250💰", callback_data="buy_chain_mail"),
         InlineKeyboardButton("🛡 700💰", callback_data="buy_shadow_plate")],
        [InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
    ])

async def shop_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if await guard(update, context):
        return
    await query.answer()
    player = get_player(query.from_user.id)
    if not player:
        await safe_edit(query, "Нет персонажа. Жми /start", None)
        return
    await transition(context, query, 'shop', shop_text(player), shop_buttons())

async def buy_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if await guard(update, context):
        return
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
        await query.answer(f"❌ Не хватает! Нужно {item['price']}💰", show_alert=True)
        return

    new_gold = player['gold'] - item['price']

    if item['type'] == 'consumable':
        add_item(uid, item_id, 1)
        update_player(uid, gold=new_gold)
        await query.answer(f"✅ {item['name']}!", show_alert=True)

    elif item['type'] == 'weapon':
        if (player.get('weapon', '') or '') == item_id:
            await query.answer("⚠️ Уже экипировано!", show_alert=True)
            return
        update_player(uid, gold=new_gold, weapon=item_id)
        await query.answer(f"✅ {item['name']}!", show_alert=True)

    elif item['type'] == 'armor':
        if (player.get('armor', '') or '') == item_id:
            await query.answer("⚠️ Уже экипировано!", show_alert=True)
            return
        update_player(uid, gold=new_gold, armor=item_id)
        await query.answer(f"✅ {item['name']}!", show_alert=True)

    player = get_player(uid)
    try:
        await query.edit_message_caption(caption=shop_text(player), parse_mode='HTML', reply_markup=shop_buttons())
    except TelegramError:
        pass

# ══════════════════════════════════════════
# Rest
# ══════════════════════════════════════════
async def rest_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if await guard(update, context):
        return
    uid = query.from_user.id
    player = get_player(uid)
    if not player:
        await query.answer("Нет персонажа. Жми /start", show_alert=True)
        return

    cost = 10 * player['level']

    if player['hp'] >= player['max_hp']:
        await query.answer("❤️ HP уже полное!", show_alert=True)
        return

    if player['gold'] < cost:
        await query.answer(f"❌ Нужно {cost}💰 для отдыха!", show_alert=True)
        return

    update_player(uid, hp=player['max_hp'], gold=player['gold'] - cost)
    player = get_player(uid)
    text = (
        f"🏕️ <b>Отдых у костра</b>\n\n"
        f"HP восстановлено!\n"
        f"❤️ {player['hp']}/{player['max_hp']}  {hp_bar(player['hp'], player['max_hp'])}\n"
        f"💰 −{cost}"
    )
    await transition(context, query, 'rest', text, InlineKeyboardMarkup([
        [InlineKeyboardButton("⚔️ В бой!", callback_data="adventure")],
        [InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
    ]))

# ══════════════════════════════════════════
# Adventure — location select
# ══════════════════════════════════════════
async def adventure_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if await guard(update, context):
        return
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
    await transition(context, query, 'battle_arena', text, InlineKeyboardMarkup(buttons))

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
    if await guard(update, context):
        return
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
    cls_info = CLASSES[player['class']]

    battle = {
        'monster_key': m_key,
        'monster_hp': m['hp'],
        'monster_max_hp': m['hp'],
        'player_hp': player['hp'],
        'player_max_hp': player['max_hp'],
        'player_class': player['class'],
        'location': loc_id,
        'power_buff': 0,
        'ability_cd': 0,  # ready from start
        'defend_stacks': 0,  # stacks for counter-attack
        'turn': 0,
        'stunned': False,  # monster stunned
    }
    context.user_data['battle'] = battle

    atk = player_total_atk(player)
    df = player_total_def(player)
    text = (
        f"⚔️ <b>{m['name']}</b> появился!\n\n"
        f"👹 {m['hp']}/{m['hp']}  {hp_bar(m['hp'], m['hp'])}\n"
        f"❤️ {player['hp']}/{player['max_hp']}  {hp_bar(player['hp'], player['max_hp'])}\n\n"
        f"⚔️ {atk}  🛡 {df}  |  {cls_info['ability']} — готово!"
    )
    await transition(context, query, m['image'], text, battle_kb(battle, uid))

# ══════════════════════════════════════════
# Battle actions
# ══════════════════════════════════════════
async def battle_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if await guard(update, context):
        return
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
    cls = battle.get('player_class', 'warrior')

    p_atk = player_total_atk(player) + battle.get('power_buff', 0)
    p_def = player_total_def(player)

    battle['turn'] = battle.get('turn', 0) + 1

    # Reduce ability cooldown
    if battle.get('ability_cd', 0) > 0:
        battle['ability_cd'] -= 1

    skip_monster_turn = False

    # ── Player turn ──
    if action == 'attack':
        # Base damage
        base_dmg = max(1, p_atk - m['defense'] + random.randint(-2, 4))

        # Class passive bonuses
        crit_chance = 0.12
        if cls == 'archer':
            crit_chance = 0.20  # Archer has higher crit

        crit = random.random() < crit_chance
        if crit:
            base_dmg = int(base_dmg * 1.8)
            log += f"💥 <b>КРИТ!</b> −{base_dmg} HP врагу\n"
        else:
            log += f"⚔️ −{base_dmg} HP врагу\n"

        # If had defend stacks, add bonus damage (counter-attack)
        if battle.get('defend_stacks', 0) > 0:
            bonus = battle['defend_stacks'] * 3
            base_dmg += bonus
            log += f"💢 Контратака +{bonus} урона!\n"
            battle['defend_stacks'] = 0

        battle['monster_hp'] -= base_dmg

    elif action == 'defend':
        # Defend: block most damage + build counter-attack stacks
        battle['defend_stacks'] = battle.get('defend_stacks', 0) + 1
        stacks = battle['defend_stacks']

        # Warrior gets extra defense bonus
        def_bonus = 8 if cls == 'warrior' else 5
        reduced_def = p_def + def_bonus
        monster_dmg = max(0, m['attack'] - reduced_def + random.randint(-2, 1))
        battle['player_hp'] -= monster_dmg

        if monster_dmg == 0:
            log += f"🛡 <b>Полная блокировка!</b>\n"
        else:
            log += f"🛡 Блок! Всего −{monster_dmg} HP\n"
        log += f"💢 Контратака x{stacks} (следующая атака усилена)\n"
        skip_monster_turn = True

    elif action == 'ability':
        cd = CLASSES[cls]['ability_cd']

        if cls == 'warrior':
            # Shield bash: stun + 80% damage
            dmg = max(1, int(p_atk * 0.8) - m['defense'] + random.randint(0, 3))
            battle['monster_hp'] -= dmg
            battle['stunned'] = True
            log += f"🔰 <b>Удар щитом!</b> −{dmg} HP, враг оглушён!\n"

        elif cls == 'mage':
            # Fireball: 200% damage, ignores defense
            dmg = max(1, int(p_atk * 2.0) + random.randint(0, 5))
            battle['monster_hp'] -= dmg
            log += f"🔥 <b>Огненный шар!</b> −{dmg} HP!\n"

        elif cls == 'archer':
            # Precise shot: guaranteed x2.5 crit
            dmg = max(1, int((p_atk - m['defense'] + random.randint(0, 4)) * 2.5))
            battle['monster_hp'] -= dmg
            log += f"🎯 <b>Точный выстрел!</b> −{dmg} HP!\n"

        battle['ability_cd'] = cd

    elif action == 'ability_cd':
        await query.answer(f"⏳ Способность перезаряжается: ещё {battle.get('ability_cd', 0)} ходов", show_alert=True)
        return

    elif action == 'potion':
        inv = get_inventory(uid)
        if inv.get('health_potion', 0) > 0:
            heal = 50
            battle['player_hp'] = min(battle['player_hp'] + heal, battle['player_max_hp'])
            remove_item(uid, 'health_potion', 1)
            log += f"🧪 +{heal} HP\n"
        else:
            log += "🧪 Нет зелий!\n"

    elif action == 'big_potion':
        inv = get_inventory(uid)
        if inv.get('big_potion', 0) > 0:
            heal = 120
            battle['player_hp'] = min(battle['player_hp'] + heal, battle['player_max_hp'])
            remove_item(uid, 'big_potion', 1)
            log += f"🧪 +{heal} HP\n"
        else:
            log += "🧪 Нет больших зелий!\n"

    elif action == 'elixir':
        inv = get_inventory(uid)
        if inv.get('power_elixir', 0) > 0:
            battle['power_buff'] = battle.get('power_buff', 0) + 5
            remove_item(uid, 'power_elixir', 1)
            log += f"⚡ +5 ATK на этот бой!\n"
        else:
            log += "⚡ Нет эликсиров!\n"

    elif action == 'flee':
        # Flee chance depends on HP ratio — lower HP = higher chance
        hp_ratio = battle['player_hp'] / max(1, battle['player_max_hp'])
        flee_chance = 0.3 + (1 - hp_ratio) * 0.3  # 30-60%
        if random.random() < flee_chance:
            update_player(uid, hp=max(1, battle['player_hp']))
            context.user_data.pop('battle', None)
            text = f"🏃 Ты сбежал!\n❤️ {battle['player_hp']}/{battle['player_max_hp']}"
            await safe_edit(query, text, after_battle_kb())
            return
        else:
            monster_dmg = max(1, m['attack'] - p_def + random.randint(0, 3))
            battle['player_hp'] -= monster_dmg
            log += f"❌ Не сбежал! −{monster_dmg} HP\n"
            skip_monster_turn = True

    # ── Monster turn ──
    if not skip_monster_turn and battle['monster_hp'] > 0:
        if battle.get('stunned', False):
            log += f"😵 Враг оглушён, пропускает ход!\n"
            battle['stunned'] = False
        else:
            # Dodge chance
            dodge_chance = 0.08
            if cls == 'archer':
                dodge_chance = 0.18  # Archer dodges more

            if random.random() < dodge_chance:
                log += f"💨 Уклонение!\n"
            else:
                monster_dmg = max(1, m['attack'] - p_def + random.randint(-2, 3))
                battle['player_hp'] -= monster_dmg
                log += f"👹 −{monster_dmg} HP\n"

    # ── Death ──
    if battle['player_hp'] <= 0:
        lost_gold = max(0, player['gold'] // 10)
        update_player(uid, hp=player['max_hp'], gold=player['gold'] - lost_gold)
        context.user_data.pop('battle', None)
        text = f"{log}\n💀 <b>Ты погиб!</b>\nHP восстановлено."
        if lost_gold > 0:
            text += f"\n💰 −{lost_gold} золота"
        await safe_edit(query, text, after_battle_kb())
        return

    # ── Victory ──
    if battle['monster_hp'] <= 0:
        gold = random.randint(*m['gold'])
        exp = m['exp']

        bonus_gold = 0
        if battle['player_hp'] > battle['player_max_hp'] * 0.8:
            bonus_gold = gold // 4
            gold += bonus_gold

        drop_text = ""
        if random.random() < 0.25:
            add_item(uid, 'health_potion', 1)
            drop_text += "\n🧪 +зелье здоровья"
        if m['exp'] >= 100 and random.random() < 0.1:
            add_item(uid, 'big_potion', 1)
            drop_text += "\n🧪 +большое зелье"

        artifact_text = ""
        if battle['monster_key'] == 'lich_king' and player['artifacts'] < 3:
            update_player(uid, artifacts=player['artifacts'] + 1)
            artifact_text = f"\n\n🏆 <b>АРТЕФАКТ!</b> ({player['artifacts']+1}/3)"
            if player['artifacts'] + 1 >= 3:
                artifact_text += "\n\n🎉 <b>ВСЕ АРТЕФАКТЫ СОБРАНЫ!</b>\nМир спасён!"

        update_player(uid, hp=battle['player_hp'], gold=player['gold'] + gold, exp=player['exp'] + exp)

        lvl_text = ""
        while level_up_player(uid):
            p = get_player(uid)
            lvl_text += f"\n🎉 <b>УРОВЕНЬ {p['level']}!</b>"

        context.user_data.pop('battle', None)
        text = f"{log}\n🏆 <b>Победа!</b>\n+{exp} XP  +{gold}💰"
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
    if battle.get('power_buff', 0) > 0:
        text += f"\n⚡ +{battle['power_buff']} ATK"
    if battle.get('defend_stacks', 0) > 0:
        text += f"\n💢 Контратака x{battle['defend_stacks']}"

    await safe_edit(query, text, battle_kb(battle, uid))

# ══════════════════════════════════════════
# Help
# ══════════════════════════════════════════
async def help_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if await guard(update, context):
        return
    await query.answer()
    text = (
        "❓ <b>Помощь</b>\n\n"
        "🎯 Собери 3 артефакта Короля-Лича!\n\n"
        "<b>Бой:</b>\n"
        "⚔️ Атака — обычный удар\n"
        "🛡 Защита — блокирует урон, копит\n"
        "   контратаку (+3 к след. атаке)\n"
        "🔥 Способность — уникальная для класса\n"
        "🧪 Зелья — лечение в бою\n"
        "🏃 Побег — чем меньше HP, тем легче\n\n"
        "<b>Классы:</b>\n"
        "⚔️ Воин — оглушение, доп. блок\n"
        "🔮 Маг — огромный урон способностью\n"
        "🏹 Лучник — криты, уклонение\n\n"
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
    await query.answer("⚠️ Кнопка устарела", show_alert=False)
    try:
        await query.edit_reply_markup(reply_markup=None)
    except TelegramError:
        pass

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
