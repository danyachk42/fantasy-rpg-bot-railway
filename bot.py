#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fantasy RPG Bot — Мир Пепельного Солнца v5"""

import logging, random, os
from database import (
    init_db, create_player, get_player, update_player,
    level_up_player, get_inventory, add_item, remove_item, reset_player
)

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from telegram.error import TelegramError

logging.basicConfig(format=\'%(asctime)s - %(levelname)s - %(message)s\', level=logging.INFO)
logger = logging.getLogger(__name__)

# ══════════════════════════════════════════
# DATA
# ══════════════════════════════════════════

IMAGES = {
    \'main_menu\': \'images/main_menu.jpg\',
    \'class_warrior\': \'images/class_warrior.jpg\',
    \'class_mage\': \'images/class_mage.jpg\',
    \'class_archer\': \'images/class_archer.jpg\',
    \'enemy_skeleton\': \'images/enemy_skeleton.jpg\',
    \'enemy_dark_knight\': \'images/enemy_dark_knight.jpg\',
    \'enemy_necromancer\': \'images/enemy_necromancer.jpg\',
    \'enemy_dragon\': \'images/enemy_dragon.jpg\',
    \'boss_lich_king\': \'images/boss_lich_king.jpg\',
    \'location_forest\': \'images/location_forest.jpg\',
    \'location_ruins\': \'images/location_ruins.jpg\',
    \'location_castle\': \'images/location_castle.jpg\',
    \'location_dungeon\': \'images/location_dungeon.jpg\',
    \'battle_arena\': \'images/battle_arena.jpg\',
    \'shop\': \'images/shop.jpg\',
    \'rest\': \'images/rest.jpg\',
}

CLASSES = {
    \'warrior\': {
        \'hp\': 150, \'attack\': 16, \'defense\': 14,
        \'name\': \'⚔️ Воин\', \'desc\': \'Танк. Много HP и защиты.\',
        \'ability\': \'🔰 Удар щитом\',
        \'ability_desc\': \'Оглушает врага на 1 ход + наносит урон\',
        \'ability_cd\': 3,
        \'passive': '+30% блок при защите',
        'level_bonuses': {
            1: {'hp': 18, 'attack': 2, 'defense': 2, 'new_ability': None},
            5: {'new_ability': 'Мощный удар'},
            10: {'hp': 25, 'attack': 3, 'defense': 3, 'new_ability': None},
        },
    },
    \'mage\': {
        \'hp\': 90, \'attack\': 24, \'defense\': 6,
        \'name\': \'🔮 Маг\', \'desc\': \'Нукер. Огромный урон.\',
        \'ability\': \'🔥 Огненный шар\',
        \'ability_desc\': \'Наносит 200% урона, игнорируя защиту\',
        \'ability_cd\': 4,
        \'passive': '+20% к урону всех атак',
        'level_bonuses': {
            1: {'hp': 8, 'attack': 4, 'defense': 1, 'new_ability': None},
            5: {'new_ability': 'Ледяная стрела'},
            10: {'hp': 12, 'attack': 6, 'defense': 2, 'new_ability': None},
        },
    },
    \'archer\': {
        \'hp\': 115, \'attack\': 19, \'defense\': 9,
        \'name\': \'🏹 Лучник\', \'desc\': \'Баланс. Крит и уклонение.\',
        \'ability\': \'🎯 Точный выстрел\',
        \'ability_desc\': \'Гарантированный крит x2.5\',
        \'ability_cd\': 3,
        \'passive': '25% крит, 20% уклонение',
        'level_bonuses': {
            1: {'hp': 12, 'attack': 3, 'defense': 1, 'new_ability': None},
            5: {'new_ability': 'Отравленная стрела'},
            10: {'hp': 18, 'attack': 4, 'defense': 2, 'new_ability': None},
        },
    },
}

LOCATIONS = {
    \'ruins\':   {\'name\': \'🏚️ Руины\',        \'min_lvl\': 1,  \'monsters\': [\'skeleton\', \'zombie\]},
    \'forest\':  {\'name\': \'🌲 Проклятый лес\', \'min_lvl\': 3,  \'monsters\': [\'shadow_wolf\', \'bandit\]},
    \'castle\':  {\'name\': \'🏰 Замок Лича\',    \'min_lvl\': 6,  \'monsters\': [\'death_knight\', \'necromancer\]},
    \'dungeon\': {\'name\': \'⛓️ Подземелье\',    \'min_lvl\': 10, \'monsters\': [\'dragon\', \'l    \'skeleton\':     {\'hp\': 60,  \'attack\': 18, \'defense\': 5,  \'exp\': 45,  \'gold\': (12, 25),  \'name\': \'💀 Скелет-воин\',      \'image\': \'enemy_skeleton\',     \'ai\': \'aggressive\'    \'zombie\':       {\'hp\': 80,  \'attack\': 16, \'defense\': 6,  \'exp\': 55,  \'gold\': (15, 28),  \'name\': \'🧟 Зомби\',            \'image\': \'enemy_skeleton\',     \'ai\': \'tank\', \'difficulty_multiplier\    \'shadow_wolf\':  {\'hp\': 90,  \'attack\': 26, \'defense\': 8,  \'exp\': 90,  \'gold\': (22, 40),  \'name\': \'🐺 Волк-тень\',        \'image\': \'enemy_dark_knight\',    \'bandit\':       {\'hp\': 100, \'attack\': 24, \'defense\': 10, \'exp\': 100, \'gold\': (28, 45),  \'name\': \'🗡️ Бандит\',           \'image\': \'enemy_dark_knight\',  \'ai\': \'smart    \'death_knight\': {\'hp\': 160, \'attack\': 34, \'defense\': 14, \'exp\': 180, \'gold\': (50, 85),  \'name\': \'⚔️ Рыцарь Смерти\',   \'image\': \'enemy_dark_knight\',  \'ai\': \'smart\    \'necromancer\':  {\'hp\': 130, \'attack\': 38, \'defense\': 9,  \'exp\': 200, \'gold\': (55, 90),  \'name\': \'🧙 Некромант\',         \'image\': \'enemy_necromancer\',  \'ai\': \'caster\', \'difficulty_    \'dragon\':       {\'hp\': 280, \'attack\': 42, \'defense\': 18, \'exp\': 350, \'gold\': (100, 180),\'name\': \'🐉 Дракон\',            \'image\': \'enemy_dragon\',       \'ai\': \'a    \'lich_king\':    {\'hp\': 500, \'attack\': 50, \'defense\': 22, \'exp\': 1200,\'gold\': (300, 600),\'name\': \'👑 Король-Лич Азатот\', \'image\': \'boss_lich_king\',     \'ai\': \'boss\', \'difficulty_multiplier\': 3.0},

# ── Shop items ──
SHOP_ITEMS = {
    \'health_potion\':  {\'name\': \'🧪 Зелье здоровья\',     \'price\': 30,  \'type\': \'consumable\', \'desc\': \'+50 HP\'}, # Changed to +10-25 HP
    \'big_potion\':     {\'name\': \'🧪 Большое зелье\',      \'price\': 80,  \'type\': \'consumable\', \'desc\': \'+120 HP\'}, # Changed to +30-50 HP
    \'power_elixir\':   {\'name\': \'⚡ Эликсир силы\',        \'price\': 60,  \'type\': \'consumable\', \'desc\': \'+5 ATK на бой\'}, # Unchanged
    \'iron_sword\':     {\'name\': \'🗡️ Железный меч\',       \'price\': 100, \'type\': \'weapon\',     \'desc\': \'+5 ATK\',  \'atk\': 5, \'def\': 0},
    \'dark_blade\':     {\'name\': \'⚔️ Тёмный клинок\',      \'price\': 300, \'type\': \'weapon\',     \'desc\': \'+12 ATK\', \'atk\': 12, \'def\': 0},
    \'dragon_slayer\':  {\'name\': \'🔥 Убийца драконов\',     \'price\': 800, \'type\': \'weapon\',     \'desc\': \'+22 ATK\', \'atk\': 22, \'def\': 0},
    \'leather_armor\':  {\'name\': \'🛡 Кожаная броня\',       \'price\': 80,  \'type\': \'armor\',      \'desc\': \'+4 DEF\',  \'atk\': 0, \'def\': 4},
    \'chain_mail\':     {\'name\': \'🛡 Кольчуга\',            \'price\': 250, \'type\': \'armor\',      \'desc\': \'+10 DEF\', \'atk\': 0, \'def\': 10},
    \'shadow_plate\':   {\'name\': \'🛡 Теневая броня\',       \'price\': 700, \'type\': \'armor\',      \'desc\': \'+18 DEF\', \'atk\': 0, \'def\': 18},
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
    return \'▰\' * filled + \'▱\' * (length - filled)

def get_equip_bonus(player):
    atk_bonus = 0
    def_bonus = 0
    w = player.get(\'weapon\', \'\') or \'\'
    a = player.get(\'armor\', \'\') or \'\'
    if w in SHOP_ITEMS:
        atk_bonus += SHOP_ITEMS[w].get(\'atk\', 0)
    if a in SHOP_ITEMS:
        def_bonus += SHOP_ITEMS[a].get(\'def\', 0)
    return atk_bonus, def_bonus

def player_total_atk(player):
    ab, _ = get_equip_bonus(player)
    return player[\'attack\'] + ab

def player_total_def(player):
    _, db = get_equip_bonus(player)
    return player[\'defense\'] + db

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
        await query.edit_message_text(text, parse_mode=\'HTML\', reply_markup=markup)
    except TelegramError:
        try:
            await query.edit_message_caption(caption=text, parse_mode=\'HTML\', reply_markup=markup)
        except TelegramError:
            try:
                await query.message.reply_text(text, parse_mode=\'HTML\', reply_markup=markup)
            except TelegramError:
                pass

async def send_photo_msg(chat, image_key, text, markup):
    path = img(image_key)
    try:
        if path:
            with open(path, \'rb\') as f:
                return await chat.send_photo(photo=f, caption=text, reply_markup=markup, parse_mode=\'HTML\')
    except TelegramError as e:
        logger.error(f"Photo send error: {e}")
    return await chat.send_message(text=text, reply_markup=markup, parse_mode=\'HTML\')

def set_active(context, msg):
    context.user_data[\'active_msg\'] = msg.message_id

def is_active(context, query):
    active = context.user_data.get(\'active_msg\')
    if active is None:
        return True
    return query.message.message_id == active

async def transition(context, query, image_key, text, markup):
    await safe_delete(query.message)
    msg = await send_photo_msg(query.message.chat, image_key, text, markup)
    set_active(context, msg)
    return msg

# ══════════════════════════════════════════
# ENEMY AI
# ══════════════════════════════════════════

def enemy_choose_action(battle, m):
    """Enemy AI chooses action based on personality type."""
    ai = m.get(\'ai\', \'aggressive\')
    hp_ratio = battle[\'monster_hp\'] / max(1, battle[\'monster_max_hp\'])
    turn = battle.get(\'turn\', 1)

    # Enemy healing logic (once per battle, random 5-20 HP)
    if not battle.get(\'enemy_healed\', False) and m[\'hp\'] < m[\'max_hp\'] * 0.5 and random.random() < 0.3: # 30% chance to heal if below 50% HP
        return \'heal\'

    if ai == \'aggressive\':
        # Mostly attacks, rarely defends
        r = random.random()
        if r < 0.15:
            return \'defend\'
        if r < 0.25:
            return \'heavy\'  # heavy attack
        return \'attack\'

    elif ai == \'tank\':
        # Defends a lot, counter-attacks
        r = random.random()
        if r < 0.35:
            return \'defend\'
        if r < 0.5:
            return \'heavy\'
        return \'attack\'

    elif ai == \'smart\':
        # Adapts to situation
        r = random.random()
        if battle.get(\'player_defending\', False) and r < 0.5:
            return \'defend\'  # waits out player\'s defense
        if r < 0.2:
            return \'heavy\'
        if r < 0.35:
            return \'defend\'
        return \'attack\'

    elif ai == \'caster\':
        # Alternates between spells and normal attacks
        r = random.random()
        if turn % 3 == 0:
            return \'spell\'  # every 3rd turn casts spell
        if r < 0.3:
            return \'spell\'
        return \'attack\'

    elif ai == \'boss\':
        # Boss has all abilities, uses them strategically
        r = random.random()
        if turn % 4 == 0:
            return \'spell\'
        if r < 0.2:
            return \'heavy\'
        if r < 0.35:
            return \'defend\'
        return \'attack\'

    return \'attack\'

def execute_enemy_action(action, battle, m, p_def, cls):
    """Execute enemy action and return (damage_to_player, log_text)."""
    base_atk = m[\'attack\']
    log = ""
    damage_to_player = 0

    if action == \'attack\':
        damage_to_player = max(1, base_atk - p_def + random.randint(-3, 3))
        log = f"👹 Враг атакует! −{damage_to_player} HP"

    elif action == \'heavy\':
        damage_to_player = max(1, int(base_atk * 1.5) - p_def + random.randint(0, 5))
        log = f"💥 Враг наносит <b>мощный удар!</b> −{damage_to_player} HP"

    elif action == \'defend\':
        battle[\'enemy_defending\'] = True
        log = f"🛡 Враг готовится к защите!"

    elif action == \'spell\':
        # Example spell logic: ignores some defense
        damage_to_player = max(1, int(base_atk * 1.3) - int(p_def / 2) + random.randint(0, 4))
        log = f"🔮 Враг кастует заклинание! −{damage_to_player} HP"

    elif action == \'heal\':
        heal_amount = random.randint(5, 20)
        m[\'hp\'] = min(m[\'max_hp\'], m[\'hp\'] + heal_amount)
        battle[\'enemy_healed\'] = True
        log = f"💚 Враг восстанавливает {heal_amount} HP!\n"

    return damage_to_player, log

# ══════════════════════════════════════════
# Handlers
# ══════════════════════════════════════════

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    player = get_player(uid)

    if not player:
        text = "Приветствую, искатель приключений! Выбери свой класс:"
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton(CLASSES[\'warrior\'][\'name\'], callback_data="select_class_warrior")],
            [InlineKeyboardButton(CLASSES[\'mage\'][\'name\'], callback_data="select_class_mage")],
            [InlineKeyboardButton(CLASSES[\'archer\'][\'name\'], callback_data="select_class_archer")],
        ])
        await send_photo_msg(update.effective_chat, \'main_menu\', text, markup)
    else:
        await main_menu_cb(update, context)

async def reset_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    reset_player(uid)
    await update.effective_message.reply_text("Прогресс сброшен. Начните заново с /start")

async def select_class_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = query.from_user.id
    cls = query.data.replace("select_class_", "")

    if cls not in CLASSES:
        await safe_edit(query, "Неверный класс.", None)
        return

    create_player(uid, query.from_user.username, cls)
    player = get_player(uid)
    text = (
        f"Ты выбрал класс: <b>{CLASSES[cls][\'name\']}</b>!\n\n"
        f"HP: {player[\'hp\]}\n"
        f"ATK: {player[\'attack\]}\n"
        f"DEF: {player[\'defense\]}\n\n"
        f"{CLASSES[cls][\'desc\]}"
    )
    await transition(context, query, CLASSES[cls][\'image\'], text, InlineKeyboardMarkup([
        [InlineKeyboardButton("Начать приключение!", callback_data="main_menu")],
    ]))

def main_menu_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⚔️ В бой!", callback_data="adventure")],
        [InlineKeyboardButton("🎒 Инвентарь", callback_data="inventory")],
        [InlineKeyboardButton("🛒 Магазин", callback_data="shop")],
        [InlineKeyboardButton("🏕️ Отдых", callback_data="rest")],
        [InlineKeyboardButton("📊 Статистика", callback_data="stats")],
    ])

def menu_text(player):
    cls = CLASSES[player[\'class\']]
    atk = player_total_atk(player)
    df = player_total_def(player)
    return (
        f"<b>{player[\'username\']}</b>, Ур. {player[\'level\']} {cls[\'name\]}\n\n"
        f"❤️ {player[\'hp\]}/{player[\'max_hp\]}  {hp_bar(player[\'hp\'], player[\'max_hp\])}\n"
        f"⚔️ Атака: {atk}  🛡 Защита: {df}\n"
        f"💰 Золото: {player[\'gold\]}  ✨ Опыт: {player[\'exp\]}/{exp_needed(player[\'level\])}"
    )

async def main_menu_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if await guard(update, context):
        return
    await query.answer()
    uid = query.from_user.id
    player = get_player(uid)
    if not player:
        await safe_edit(query, "Нет персонажа. Жми /start", None)
        return
    await transition(context, query, \'main_menu\', menu_text(player), main_menu_kb())

async def stats_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if await guard(update, context):
        return
    await query.answer()
    uid = query.from_user.id
    player = get_player(uid)
    if not player:
        await safe_edit(query, "Нет персонажа. Жми /start", None)
        return

    cls = CLASSES[player[\'class\']]
    atk_bonus, def_bonus = get_equip_bonus(player)
    weapon_name = SHOP_ITEMS.get(player.get(\'weapon\'), {}).get(\'name\', \'Нет\')
    armor_name = SHOP_ITEMS.get(player.get(\'armor\'), {}).get(\'name\', \'Нет\')

    text = (
        f"📊 <b>Статистика персонажа</b>\n\n"
        f"Имя: {player[\'username\]}\n"
        f"Класс: {cls[\'name\]}\n"
        f"Уровень: {player[\'level\]}\n"
        f"Опыт: {player[\'exp\]}/{exp_needed(player[\'level\])}\n"
        f"Здоровье: {player[\'hp\]}/{player[\'max_hp\]}\n"
        f"Атака: {player[\'attack\]} (+{atk_bonus} от снаряжения)\n"
        f"Защита: {player[\'defense\]} (+{def_bonus} от снаряжения)\n"
        f"Золото: {player[\'gold\]}\n"
        f"Оружие: {weapon_name}\n"
        f"Броня: {armor_name}\n\n"
        f"Способность: {cls[\'ability\']} (КД: {cls[\'ability_cd\]})\n"
        f"Пассивка: {cls[\'passive\]}"
    )
    await safe_edit(query, text, InlineKeyboardMarkup([
        [InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
    ]))

async def inventory_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if await guard(update, context):
        return
    await query.answer()
    uid = query.from_user.id
    player = get_player(uid)
    if not player:
        await safe_edit(query, "Нет персонажа. Жми /start", None)
        return

    inv = get_inventory(uid)
    lines = []
    for item_id, qty in inv.items():
        si = SHOP_ITEMS.get(item_id)
        if si:
            lines.append(f"{si[\'name\']} x{qty}")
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
        f"🛒 <b>Магазин</b>  💰 {player[\'gold\]}\n\n"
        f"<b>Расходники:</b>\n"
        f"🧪 Зелье — 30💰 (+10-25 HP)\n"
        f"🧪 Большое — 80💰 (+30-50 HP)\n"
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
    await transition(context, query, \'shop\', shop_text(player), shop_buttons())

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

    if player[\'gold\'] < item[\'price\']:
        await query.answer(f"❌ Не хватает! Нужно {item[\'price\]}💰", show_alert=True)
        return

    new_gold = player[\'gold\'] - item[\'price\']

    if item[\'type\'] == \'consumable\':
        add_item(uid, item_id, 1)
        update_player(uid, gold=new_gold)
        await query.answer(f"✅ {item[\'name\]}!", show_alert=True)

    elif item[\'type\'] == \'weapon\':
        if (player.get(\'weapon\', \'\') or \'\') == item_id:
            await query.answer("⚠️ Уже экипировано!", show_alert=True)
            return
        update_player(uid, gold=new_gold, weapon=item_id)
        await query.answer(f"✅ {item[\'name\]}!", show_alert=True)

    elif item[\'type\'] == \'armor\':
        if (player.get(\'armor\', \'\') or \'\') == item_id:
            await query.answer("⚠️ Уже экипировано!", show_alert=True)
            return
        update_player(uid, gold=new_gold, armor=item_id)
        await query.answer(f"✅ {item[\'name\]}!", show_alert=True)

    player = get_player(uid)
    try:
        await query.edit_message_caption(caption=shop_text(player), parse_mode=\'HTML\', reply_markup=shop_buttons())
    except TelegramError:
        pass

# ══════════════════════════════════════════
# Rest
# ══════════════════════════════════════════
async def rest_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if await guard(update, context):
        return
    await query.answer()
    uid = query.from_user.id
    player = get_player(uid)
    if not player:
        await query.answer("Нет персонажа. Жми /start", show_alert=True)
        return

    cost = 10 * player[\'level\']

    if player[\'hp\'] >= player[\'max_hp\']:
        await query.answer("❤️ HP уже полное!", show_alert=True)
        return

    if player[\'gold\'] < cost:
        await query.answer(f"❌ Нужно {cost}💰 для отдыха!", show_alert=True)
        return

    update_player(uid, hp=player[\'max_hp\'], gold=player[\'gold\] - cost)
    player = get_player(uid)
    text = (
        f"🏕️ <b>Отдых у костра</b>\n\n"
        f"HP восстановлено!\n"
        f"❤️ {player[\'hp\]}/{player[\'max_hp\]}  {hp_bar(player[\'hp\'], player[\'max_hp\])}\n"
        f"💰 −{cost}"
    )
    await transition(context, query, \'rest\', text, InlineKeyboardMarkup([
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
    uid = query.from_user.id
    player = get_player(uid)
    if not player:
        await safe_edit(query, "Нет персонажа. Жми /start", None)
        return
    context.user_data.pop(\'battle\', None)

    lvl = player[\'level\']
    buttons = []
    for loc_id, loc in LOCATIONS.items():
        if lvl >= loc[\'min_lvl\']:
            buttons.append([InlineKeyboardButton(f"{loc[\'name\]}", callback_data=f"loc_{loc_id}")])
        else:
            buttons.append([InlineKeyboardButton(f"{loc[\'name\]} 🔒 ур.{loc[\'min_lvl\]}", callback_data=f"locked_{loc_id}")])
    buttons.append([InlineKeyboardButton("↩️ Меню", callback_data="main_menu")])

    text = (
        f"🗺 <b>Куда идём?</b>\n\n"
        f"Ур. {lvl}  ❤️ {player[\'hp\]}/{player[\'max_hp\]}  {hp_bar(player[\'hp\'], player[\'max_hp\])}\n"
        f"💰 Золото: {player[\'gold\]}"
    )
    await transition(context, query, \'battle_arena\', text, InlineKeyboardMarkup(buttons))

async def locked_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    loc_id = query.data.replace("locked_", "")
    loc = LOCATIONS.get(loc_id)
    if loc:
        await query.answer(f"🔒 Нужен уровень {loc[\'min_lvl\]}!", show_alert=True)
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

    if player[\'level\'] < loc[\'min_lvl\']:
        await query.answer(f"🔒 Нужен уровень {loc[\'min_lvl\]}!", show_alert=True)
        return

    m_key = random.choice(loc[\'monsters\'])
    m = MONSTERS[m_key]
    cls_info = CLASSES[player[\'class\']]

    battle = {
        \'monster_key\': m_key,
        \'monster_hp\': m[\'hp\'],
        \'monster_max_hp\': m[\'hp\'],
        \'player_hp\': player[\'hp\'],
        \'player_max_hp\': player[\'max_hp\'],
        \'player_class\': player[\'class\'],
        \'location\': loc_id,
        \'power_buff\': 0,
        \'ability_cd\': 0,
        \'defend_stacks\': 0,
        \'turn\': 0,
        \'stunned\': False,
        \'enemy_defending\': False,
        \'player_defending\': False,
        \'enemy_healed\': False, # New flag for enemy healing
    }
    context.user_data[\'battle\'] = battle

    text = (
        f"⚔️ <b>{m[\'name\']}</b> появился!\n\n"
        f"👹 {m[\'hp\]}/{m[\'hp\]}  {hp_bar(m[\'hp\'], m[\'hp\])}\n"
        f"❤️ {player[\'hp\]}/{player[\'max_hp\]}  {hp_bar(player[\'hp\'], player[\'max_hp\])}\n\n"
        f"Ход 1 — Выбери действие!"
    )
    await transition(context, query, m["image"], text, battle_kb(battle, uid))

def battle_kb(battle, uid):
    inv = get_inventory(uid)
    cls = battle.get(\'player_class\', \'warrior\')
    cd = battle.get(\'ability_cd\', 0)
    cls_info = CLASSES[cls]

    row1 = [InlineKeyboardButton("⚔️ Атака", callback_data="act_attack"),
            InlineKeyboardButton("🛡 Защита", callback_data="act_defend")]

    if cd <= 0:
        row1.append(InlineKeyboardButton(cls_info[\'ability\'].split(\' \')[0] + " Спец.", callback_data="act_ability"))
    else:
        row1.append(InlineKeyboardButton(f"⏳ {cd}", callback_data="act_ability_cd"))

    row2 = []
    if inv.get(\'health_potion\', 0) > 0:
        row2.append(InlineKeyboardButton(f"🧪 HP ({inv[\'health_potion\]})", callback_data="act_potion"))
    if inv.get(\'big_potion\', 0) > 0:
        row2.append(InlineKeyboardButton(f"🧪 Бол. ({inv[\'big_potion\]})", callback_data="act_big_potion"))
    if inv.get(\'power_elixir\', 0) > 0:
        row2.append(InlineKeyboardButton(f"⚡ ATK ({inv[\'power_elixir\]})", callback_data="act_elixir"))



    rows = [row1]
    if row2:
        rows.append(row2)

    return InlineKeyboardMarkup(rows)

# ══════════════════════════════════════════
# Battle actions
# ══════════════════════════════════════════
async def enemy_turn_callback(context: ContextTypes.DEFAULT_TYPE):
    job_data = context.job.data
    chat_id = job_data["chat_id"]
    uid = job_data["user_id"]
    message_id = job_data["message_id"]

    player = get_player(uid)
    battle = context.user_data.get("battle")

    if not player or not battle:
        # Battle ended or not found, do nothing
        return

    m = MONSTERS[battle["monster_key"]]
    log = ""

    # Enemy turn logic
    enemy_action = enemy_choose_action(battle, m)
    damage_to_player, action_log = execute_enemy_action(enemy_action, battle, m, player_total_def(player), player[\'class\'])
    player["hp"] -= damage_to_player
    log += action_log

    # Update battle state
    update_player(uid, hp=player["hp"])
    context.user_data["battle"] = battle

    # Check for battle end conditions after enemy turn
    if player["hp"] <= 0:
        # Player defeated
        text = f"💀 <b>Поражение!</b>\n\nТы был повержен {m["name"]}."
        # Implement death mechanics here (e.g., lose gold, respawn)
        player[\'hp\'] = player[\'max_hp\'] # Restore HP
        player[\'gold\'] = int(player[\'gold\] * 0.9) # Lose 10% gold
        update_player(uid, hp=player[\'hp\'], gold=player[\'gold\])
        context.user_data.pop("battle", None)
        await context.bot.edit_message_text(
            chat_id=chat_id,
            message_id=message_id,
            text=text,
            reply_markup=after_battle_kb(),
            parse_mode="HTML",
            disable_web_page_preview=True
        )
        return
    elif m["hp"] <= 0:
        # Monster defeated (should ideally be handled after player\'s turn, but good to have a check here too)
        text = f"🎉 <b>Победа!</b>\n\n"
        player["exp"] += m["exp"]
        player["gold"] += random.randint(*m["gold"])
        update_player(uid, exp=player["exp"], gold=player["gold"])
        context.user_data.pop("battle", None)
        # TODO: Implement drop_text, lvl_text, artifact_text
        await context.bot.edit_message_text(
            chat_id=chat_id,
            message_id=message_id,
            text=text,
            reply_markup=after_battle_kb(),
            parse_mode="HTML",
            disable_web_page_preview=True
        )
        return

    # If battle continues, update message and wait for player\'s next turn
    text = (
        f"{log}"
        f"👹 {m[\'hp\]}/{m[\'max_hp\]}  {hp_bar(m[\'hp\'], m[\'max_hp\])}\n"
        f"❤️ {player[\'hp\]}/{player[\'max_hp\]}  {hp_bar(player[\'hp\'], player[\'max_hp\])}\n\n"
        f"Ход 1 — Выбери действие!"
    )
    await context.bot.edit_message_text(
        chat_id=chat_id,
        message_id=message_id,
        text=text,
        reply_markup=battle_kb(battle, uid),
        parse_mode="HTML",
        disable_web_page_preview=True
    )


async def battle_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if await guard(update, context):
        return
    await query.answer()

    uid = query.from_user.id
    player = get_player(uid)
    battle = context.user_data.get("battle")

    if not player or not battle:
        await safe_edit(query, "⚠️ Бой не найден. Жми /start", InlineKeyboardMarkup([
            [InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
        ]))
        return

    m = MONSTERS[battle["monster_key"]]
    action = query.data.replace("act_", "")
    log = ""
    cls = battle.get("player_class", "warrior")

    p_atk = player_total_atk(player) + battle.get("power_buff", 0)
    p_def = player_total_def(player)

    # Mage passive: +20% damage
    atk_multiplier = 1.2 if cls == "mage" else 1.0

    # Player action logic
    if action == "attack":
        enemy_defense = battle.get("enemy_defending", False)
        damage_to_enemy = max(0, int(p_atk * atk_multiplier) - (m["defense"] if enemy_defense else 0))
        m["hp"] -= damage_to_enemy
        log += f"⚔️ Ты атакуешь! Враг теряет {damage_to_enemy} HP.\n"
        battle["enemy_defending"] = False # Reset enemy defense
    elif action == "defend":
        battle["player_defending"] = True
        log += f"🛡 Ты готовишься к защите!\n"
    elif action == "potion":
        if player["hp"] < player["max_hp"]:
            heal_amount = random.randint(10, 25) # Example heal amount
            player["hp"] = min(player["max_hp"], player["hp"] + heal_amount)
            inv = get_inventory(uid)
            inv["health_potion"] -= 1
            update_inventory(uid, inv)
            log += f"🧪 Ты используешь зелье и восстанавливаешь {heal_amount} HP.\n"
        else:
            log += f"❌ У тебя полное HP!\n"
            # Do not schedule enemy turn if player did not take a valid action
            await safe_edit(query, (
                f"{log}"
                f"👹 {m[\'hp\]}/{m[\'max_hp\]}  {hp_bar(m[\'hp\'], m[\'max_hp\])}\n"
                f"❤️ {player[\'hp\]}/{player[\'max_hp\]}  {hp_bar(player[\'hp\'], player[\'max_hp\])}\n\n"
                f"Ход 1 — Выбери действие!"
            ), battle_kb(battle, uid))
            return
    elif action == "big_potion": # Added big potion
        if player["hp"] < player["max_hp"]:
            heal_amount = random.randint(30, 50) # Example heal amount for big potion
            player["hp"] = min(player["max_hp"], player["hp"] + heal_amount)
            inv = get_inventory(uid)
            inv["big_potion"] -= 1
            update_inventory(uid, inv)
            log += f"🧪 Ты используешь большое зелье и восстанавливаешь {heal_amount} HP.\n"
        else:
            log += f"❌ У тебя полное HP!\n"
            await safe_edit(query, (
                f"{log}"
                f"👹 {m[\'hp\]}/{m[\'max_hp\]}  {hp_bar(m[\'hp\'], m[\'max_hp\])}\n"
                f"❤️ {player[\'hp\]}/{player[\'max_hp\]}  {hp_bar(player[\'hp\'], player[\'max_hp\])}\n\n"
                f"Ход 1 — Выбери действие!"
            ), battle_kb(battle, uid))
            return
    elif action == "elixir": # Added power elixir
        inv = get_inventory(uid)
        if inv.get("power_elixir", 0) > 0:
            battle["power_buff"] += 5 # Increase player attack for this battle
            inv["power_elixir"] -= 1
            update_inventory(uid, inv)
            log += f"⚡ Ты используешь эликсир силы! Атака увеличена на 5.\n"
        else:
            log += f"❌ У тебя нет эликсира силы!\n"
            await safe_edit(query, (
                f"{log}"
                f"👹 {m[\'hp\]}/{m[\'max_hp\]}  {hp_bar(m[\'hp\'], m[\'max_hp\])}\n"
                f"❤️ {player[\'hp\]}/{player[\'max_hp\]}  {hp_bar(player[\'hp\'], player[\'max_hp\])}\n\n"
                f"Ход 1 — Выбери действие!"
            ), battle_kb(battle, uid))
            return
    elif action == "ability":
        # Implement class abilities here
        if cls == \'warrior\':
            # Warrior ability: Stun and damage
            damage_to_enemy = max(0, int(p_atk * 0.9) - m[\'defense\'])
            m[\'hp\'] -= damage_to_enemy
            battle[\'stunned\'] = True
            battle[\'ability_cd\'] = CLASSES[\'warrior\'][\'ability_cd\']
            log += f"🔰 Воин использует Удар щитом! Враг оглушён и теряет {damage_to_enemy} HP.\n"
        elif cls == \'mage\':
            # Mage ability: High damage, ignores defense
            damage_to_enemy = int(p_atk * 2.0) # 200% damage
            m[\'hp\'] -= damage_to_enemy
            battle[\'ability_cd\'] = CLASSES[\'mage\'][\'ability_cd\']
            log += f"🔥 Маг использует Огненный шар! Враг теряет {damage_to_enemy} HP, игнорируя защиту.\n"
        elif cls == \'archer\':
            # Archer ability: Guaranteed critical hit
            damage_to_enemy = int(p_atk * 2.5) # 250% critical damage
            m[\'hp\'] -= damage_to_enemy
            battle[\'ability_cd\'] = CLASSES[\'archer\'][\'ability_cd\']
            log += f"🎯 Лучник использует Точный выстрел! Критический урон {damage_to_enemy} HP.\n"
        # Set ability cooldown
        battle[\'ability_cd\'] = CLASSES[cls][\'ability_cd\']

    # Update battle state after player action
    update_player(uid, hp=player["hp"])
    context.user_data["battle"] = battle

    # Check for battle end conditions after player turn
    if m["hp"] <= 0:
        # Monster defeated
        text = f"🎉 <b>Победа!</b>\n\n"
        player["exp"] += m["exp"]
        player["gold"] += random.randint(*m["gold"])
        update_player(uid, exp=player["exp"], gold=player["gold"])
        context.user_data.pop("battle", None)
        # TODO: Implement drop_text, lvl_text, artifact_text
        await safe_edit(query, text, after_battle_kb())
        return
    elif player["hp"] <= 0:
        # Player defeated (should ideally not happen after player\'s turn, but good to have a check)
        text = f"💀 <b>Поражение!</b>\n\nТы был повержен {m["name"]}."
        # Implement death mechanics here
        player[\'hp\'] = player[\'max_hp\'] # Restore HP
        player[\'gold\'] = int(player[\'gold\] * 0.9) # Lose 10% gold
        update_player(uid, hp=player[\'hp\'], gold=player[\'gold\])
        context.user_data.pop("battle", None)
        await safe_edit(query, text, after_battle_kb())
        return

    # If battle continues, schedule enemy turn
    text = (
        f"{log}"
        f"👹 {m[\'hp\]}/{m[\'max_hp\]}  {hp_bar(m[\'hp\'], m[\'max_hp\])}\n"
        f"❤️ {player[\'hp\]}/{player[\'max_hp\]}  {hp_bar(player[\'hp\'], player[\'max_hp\])}\n\n"
        f"Ход 1 — Выбери действие!"
    )
    await transition(context, query, m["image"], text, battle_kb(battle, uid))
    context.job_queue.run_once(enemy_turn_callback, 2, data={\'chat_id\': query.message.chat_id, \'user_id\': uid, \'message_id\': query.message.message_id})

    battle[\'turn\'] = battle.get(\'turn\', 0) + 1
    battle[\'player_defending\'] = False
    battle[\'enemy_defending\'] = False

    # Reduce ability cooldown
    if battle.get(\'ability_cd\', 0) > 0:
        battle[\'ability_cd\'] -= 1

def after_battle_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
        [InlineKeyboardButton("⚔️ Снова в бой!", callback_data="adventure")],
    ])

# ══════════════════════════════════════════
# Main
# ══════════════════════════════════════════
def main():
    token = os.environ.get("BOT_TOKEN")
    if not token:
        logger.error("BOT_TOKEN environment variable not set!")
        return

    init_db()

    application = Application.builder().token(token).build()

    # Commands
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("reset", reset_cmd))

    # Callbacks
    application.add_handler(CallbackQueryHandler(select_class_cb, pattern=r"^select_class_"))
    application.add_handler(CallbackQueryHandler(main_menu_cb, pattern=r"^main_menu$"))
    application.add_handler(CallbackQueryHandler(stats_cb, pattern=r"^stats$"))
    application.add_handler(CallbackQueryHandler(inventory_cb, pattern=r"^inventory$"))
    application.add_handler(CallbackQueryHandler(shop_cb, pattern=r"^shop$"))
    application.add_handler(CallbackQueryHandler(buy_cb, pattern=r"^buy_"))
    application.add_handler(CallbackQueryHandler(rest_cb, pattern=r"^rest$"))
    application.add_handler(CallbackQueryHandler(adventure_cb, pattern=r"^adventure$"))
    application.add_handler(CallbackQueryHandler(location_cb, pattern=r"^loc_"))
    application.add_handler(CallbackQueryHandler(locked_cb, pattern=r"^locked_"))
    application.add_handler(CallbackQueryHandler(battle_cb, pattern=r"^act_"))
    application.add_handler(CallbackQueryHandler(enemy_turn_callback, pattern=r"^enemy_turn$"))

    # Run the bot until the user presses Ctrl-C
    application.run_polling()

if __name__ == "__main__":
    main()
