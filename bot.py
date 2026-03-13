#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fantasy RPG Bot — Мир Пепельного Солнца"""

import logging, random, os
from database import (init_db, create_player, get_player, update_player,
                      level_up_player, get_inventory, add_item, remove_item, reset_player)

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from telegram.error import TelegramError

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# ── Images ──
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
}

# ── Classes ──
CLASSES = {
    'warrior': {'hp': 120, 'attack': 15, 'defense': 10, 'name': '⚔️ Воин', 'image': 'class_warrior'},
    'mage':    {'hp': 80,  'attack': 20, 'defense': 5,  'name': '🔮 Маг',  'image': 'class_mage'},
    'archer':  {'hp': 100, 'attack': 18, 'defense': 8,  'name': '🏹 Лучник','image': 'class_archer'},
}

# ── Locations ──
LOCATIONS = {
    'ruins':   {'name': '🏚️ Руины',        'min_lvl': 1,  'monsters': ['skeleton', 'zombie'],       'image': 'location_ruins'},
    'forest':  {'name': '🌲 Проклятый лес', 'min_lvl': 3,  'monsters': ['shadow_wolf', 'bandit'],    'image': 'location_forest'},
    'castle':  {'name': '🏰 Замок Лича',    'min_lvl': 6,  'monsters': ['death_knight', 'necromancer'],'image': 'location_castle'},
    'dungeon': {'name': '⛓️ Подземелье',    'min_lvl': 10, 'monsters': ['dragon', 'lich_king'],      'image': 'location_dungeon'},
}

# ── Monsters ──
MONSTERS = {
    'skeleton':     {'hp': 30,  'attack': 8,  'defense': 2, 'exp': 35,  'gold': (8, 15),   'name': '💀 Скелет-воин',       'image': 'enemy_skeleton'},
    'zombie':       {'hp': 40,  'attack': 10, 'defense': 3, 'exp': 45,  'gold': (10, 20),  'name': '🧟 Зомби',             'image': 'enemy_skeleton'},
    'shadow_wolf':  {'hp': 55,  'attack': 14, 'defense': 4, 'exp': 70,  'gold': (15, 30),  'name': '🐺 Волк-тень',         'image': 'enemy_dark_knight'},
    'bandit':       {'hp': 60,  'attack': 15, 'defense': 5, 'exp': 80,  'gold': (20, 35),  'name': '🗡️ Бандит',            'image': 'enemy_dark_knight'},
    'death_knight': {'hp': 90,  'attack': 18, 'defense': 7, 'exp': 130, 'gold': (30, 60),  'name': '⚔️ Рыцарь Смерти',    'image': 'enemy_dark_knight'},
    'necromancer':  {'hp': 75,  'attack': 20, 'defense': 5, 'exp': 140, 'gold': (35, 65),  'name': '🧙 Некромант',          'image': 'enemy_necromancer'},
    'dragon':       {'hp': 150, 'attack': 22, 'defense': 10,'exp': 250, 'gold': (60, 120), 'name': '🐉 Дракон',             'image': 'enemy_dragon'},
    'lich_king':    {'hp': 300, 'attack': 28, 'defense': 12,'exp': 1000,'gold': (200, 500),'name': '👑 Король-Лич Азатот',  'image': 'boss_lich_king'},
}

# ── Helpers ──
def img(key):
    p = IMAGES.get(key)
    if p and os.path.exists(p):
        return p
    return None

def hp_bar(current, maximum, length=10):
    filled = max(0, int(max(0, current) / max(1, maximum) * length))
    return '▰' * filled + '▱' * (length - filled)

MENU_BUTTONS = InlineKeyboardMarkup([
    [InlineKeyboardButton("⚔️ В бой!", callback_data="adventure")],
    [InlineKeyboardButton("📊 Стата", callback_data="stats"),
     InlineKeyboardButton("🎒 Инвентарь", callback_data="inventory")],
    [InlineKeyboardButton("❓ Помощь", callback_data="help")],
])

BATTLE_BUTTONS = InlineKeyboardMarkup([
    [InlineKeyboardButton("⚔️ Атака", callback_data="act_attack"),
     InlineKeyboardButton("🛡 Защита", callback_data="act_defend")],
    [InlineKeyboardButton("🧪 Зелье", callback_data="act_potion"),
     InlineKeyboardButton("🏃 Бежать", callback_data="act_flee")],
])

AFTER_BATTLE_BUTTONS = InlineKeyboardMarkup([
    [InlineKeyboardButton("⚔️ Ещё бой", callback_data="adventure")],
    [InlineKeyboardButton("📊 Стата", callback_data="stats"),
     InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
])

async def safe_delete(msg):
    """Try to delete a message, ignore errors."""
    try:
        await msg.delete()
    except TelegramError:
        # Try to remove buttons at least
        try:
            await msg.edit_reply_markup(reply_markup=None)
        except TelegramError:
            pass

async def safe_edit_or_send(query, text, markup, parse_mode='HTML'):
    """Try edit_message_text, if fails (photo msg) try edit_message_caption, if fails send new."""
    try:
        await query.edit_message_text(text, parse_mode=parse_mode, reply_markup=markup)
    except TelegramError:
        try:
            await query.edit_message_caption(caption=text, parse_mode=parse_mode, reply_markup=markup)
        except TelegramError:
            try:
                await query.message.reply_text(text, parse_mode=parse_mode, reply_markup=markup)
            except TelegramError:
                pass

async def send_new_msg(chat, image_key, text, markup, old_msg=None):
    """Send a new photo+caption message. Delete old message to avoid stale buttons."""
    if old_msg:
        await safe_delete(old_msg)
    path = img(image_key)
    try:
        if path:
            with open(path, 'rb') as f:
                return await chat.send_photo(photo=f, caption=text, reply_markup=markup, parse_mode='HTML')
        else:
            return await chat.send_message(text=text, reply_markup=markup, parse_mode='HTML')
    except TelegramError as e:
        logger.error(f"Send error: {e}")
        return await chat.send_message(text=text, reply_markup=markup, parse_mode='HTML')

# ═══════════════════════════════════════
# /start
# ═══════════════════════════════════════
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    player = get_player(user.id)
    context.user_data.pop('battle', None)  # clear any stale battle

    if player:
        cls = CLASSES[player['class']]
        text = (
            f"🌑 <b>Пепельное Солнце</b>\n\n"
            f"{cls['name']} <b>{player['username']}</b> · Ур. {player['level']}\n"
            f"❤️ {player['hp']}/{player['max_hp']}  ⚔️ {player['attack']}  🛡 {player['defense']}\n"
            f"💰 {player['gold']}  🏆 Артефактов: {player['artifacts']}/3"
        )
        await send_new_msg(update.message.chat, 'main_menu', text, MENU_BUTTONS)
    else:
        text = (
            f"🌑 <b>Пепельное Солнце</b>\n\n"
            f"привет, <b>{user.first_name}</b>!\n"
            f"мир погружён во тьму. Король-Лич Азатот уничтожил всё.\n\n"
            f"ты — последняя надежда. выбери класс:"
        )
        await send_new_msg(update.message.chat, 'main_menu', text, InlineKeyboardMarkup([
            [InlineKeyboardButton("⚔️ Воин — танк", callback_data="class_warrior")],
            [InlineKeyboardButton("🔮 Маг — урон", callback_data="class_mage")],
            [InlineKeyboardButton("🏹 Лучник — баланс", callback_data="class_archer")],
        ]))

# ═══════════════════════════════════════
# Class selection
# ═══════════════════════════════════════
async def class_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user

    # Prevent double creation
    if get_player(user.id):
        await safe_edit_or_send(query, "⚠️ у тебя уже есть персонаж!", MENU_BUTTONS)
        return

    class_key = query.data.replace("class_", "")
    if class_key not in CLASSES:
        return
    cls = CLASSES[class_key]

    create_player(user.id, user.first_name, class_key, CLASSES)

    text = (
        f"✅ ты теперь <b>{cls['name']}</b>!\n\n"
        f"❤️ HP: {cls['hp']}  ⚔️ ATK: {cls['attack']}  🛡 DEF: {cls['defense']}\n\n"
        f"отправляйся в бой и собери 3 артефакта!"
    )
    await send_new_msg(query.message.chat, cls['image'], text, InlineKeyboardMarkup([
        [InlineKeyboardButton("⚔️ В бой!", callback_data="adventure")],
        [InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
    ]), old_msg=query.message)

# ═══════════════════════════════════════
# Stats
# ═══════════════════════════════════════
async def stats_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    player = get_player(query.from_user.id)
    if not player:
        await safe_edit_or_send(query, "нет персонажа. жми /start", None)
        return

    cls = CLASSES[player['class']]
    exp_need = 100 * player['level']
    text = (
        f"📊 <b>Статистика</b>\n\n"
        f"{cls['name']} <b>{player['username']}</b>\n"
        f"Уровень: {player['level']}  ({player['exp']}/{exp_need} XP)\n\n"
        f"❤️ HP: {player['hp']}/{player['max_hp']}  {hp_bar(player['hp'], player['max_hp'])}\n"
        f"⚔️ Атака: {player['attack']}\n"
        f"🛡 Защита: {player['defense']}\n"
        f"💰 Золото: {player['gold']}\n"
        f"🏆 Артефакты: {player['artifacts']}/3"
    )
    await safe_edit_or_send(query, text, InlineKeyboardMarkup([
        [InlineKeyboardButton("⚔️ В бой!", callback_data="adventure")],
        [InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
    ]))

# ═══════════════════════════════════════
# Inventory
# ═══════════════════════════════════════
async def inventory_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    player = get_player(query.from_user.id)
    if not player:
        await safe_edit_or_send(query, "нет персонажа. жми /start", None)
        return

    inv = get_inventory(query.from_user.id)
    items = []
    if inv.get('health_potion', 0) > 0:
        items.append(f"🧪 Зелье здоровья x{inv['health_potion']}")
    items_text = "\n".join(items) if items else "пусто 🤷"

    text = f"🎒 <b>Инвентарь</b>\n\n{items_text}"
    await safe_edit_or_send(query, text, InlineKeyboardMarkup([
        [InlineKeyboardButton("⚔️ В бой!", callback_data="adventure")],
        [InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
    ]))

# ═══════════════════════════════════════
# Adventure — location select
# ═══════════════════════════════════════
async def adventure_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    player = get_player(query.from_user.id)
    if not player:
        await safe_edit_or_send(query, "нет персонажа. жми /start", None)
        return

    context.user_data.pop('battle', None)  # clear stale battle

    lvl = player['level']
    buttons = []
    for loc_id, loc in LOCATIONS.items():
        if lvl >= loc['min_lvl']:
            buttons.append([InlineKeyboardButton(f"{loc['name']}", callback_data=f"loc_{loc_id}")])
        else:
            buttons.append([InlineKeyboardButton(f"{loc['name']} 🔒 ур.{loc['min_lvl']}", callback_data=f"locked_{loc_id}")])
    buttons.append([InlineKeyboardButton("↩️ Меню", callback_data="main_menu")])

    text = f"🗺 <b>Куда идём?</b>\n\nТвой уровень: {lvl}"
    await safe_edit_or_send(query, text, InlineKeyboardMarkup(buttons))

# ═══════════════════════════════════════
# Locked location
# ═══════════════════════════════════════
async def locked_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    loc_id = query.data.replace("locked_", "")
    loc = LOCATIONS.get(loc_id)
    if loc:
        await query.answer(f"🔒 нужен уровень {loc['min_lvl']}!", show_alert=True)
    else:
        await query.answer("🔒 заблокировано!", show_alert=True)

# ═══════════════════════════════════════
# Location selected → battle start
# ═══════════════════════════════════════
async def location_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = query.from_user.id
    player = get_player(uid)
    if not player:
        await safe_edit_or_send(query, "нет персонажа. жми /start", None)
        return

    loc_id = query.data.replace("loc_", "")
    loc = LOCATIONS.get(loc_id)
    if not loc:
        await safe_edit_or_send(query, "локация не найдена.", None)
        return

    if player['level'] < loc['min_lvl']:
        await query.answer(f"🔒 нужен уровень {loc['min_lvl']}!", show_alert=True)
        return

    # Pick random monster
    m_key = random.choice(loc['monsters'])
    m = MONSTERS[m_key]

    battle = {
        'monster_key': m_key,
        'monster_hp': m['hp'],
        'monster_max_hp': m['hp'],
        'player_hp': player['hp'],
        'location': loc_id,
    }
    context.user_data['battle'] = battle

    text = (
        f"⚔️ <b>{m['name']}</b> появился!\n\n"
        f"❤️ Враг: {m['hp']}/{m['hp']}  {hp_bar(m['hp'], m['hp'])}\n"
        f"❤️ Ты: {player['hp']}/{player['max_hp']}  {hp_bar(player['hp'], player['max_hp'])}"
    )

    # Send new message with enemy photo, delete old to prevent stale buttons
    await send_new_msg(query.message.chat, m['image'], text, BATTLE_BUTTONS, old_msg=query.message)

# ═══════════════════════════════════════
# Battle actions
# ═══════════════════════════════════════
async def battle_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    uid = query.from_user.id
    player = get_player(uid)
    battle = context.user_data.get('battle')

    if not player or not battle:
        await safe_edit_or_send(query, "⚠️ бой не найден. жми /start", InlineKeyboardMarkup([
            [InlineKeyboardButton("🔄 /start", callback_data="restart")],
        ]))
        return

    m = MONSTERS[battle['monster_key']]
    action = query.data.replace("act_", "")
    log = ""

    # ── Player turn ──
    if action == 'attack':
        dmg = max(1, player['attack'] - m['defense'] + random.randint(-2, 3))
        battle['monster_hp'] -= dmg
        log += f"⚔️ ты нанёс <b>{dmg}</b> урона\n"

    elif action == 'defend':
        monster_dmg = max(1, m['attack'] - player['defense'] - 5 + random.randint(-1, 2))
        battle['player_hp'] -= monster_dmg
        log += f"🛡 защита! получил <b>{monster_dmg}</b> урона\n"

    elif action == 'potion':
        inv = get_inventory(uid)
        if inv.get('health_potion', 0) > 0:
            heal = 50
            battle['player_hp'] = min(battle['player_hp'] + heal, player['max_hp'])
            remove_item(uid, 'health_potion', 1)
            log += f"🧪 +{heal} HP!\n"
        else:
            log += "🧪 нет зелий!\n"

    elif action == 'flee':
        if random.random() < 0.5:
            update_player(uid, hp=max(1, battle['player_hp']))
            context.user_data.pop('battle', None)
            await safe_edit_or_send(query, "🏃 ты сбежал!", AFTER_BATTLE_BUTTONS)
            return
        else:
            monster_dmg = max(1, m['attack'] - player['defense'] + random.randint(-1, 2))
            battle['player_hp'] -= monster_dmg
            log += f"❌ не сбежал! −<b>{monster_dmg}</b> HP\n"

    # ── Monster turn (attack/potion only, defend already handled) ──
    if action in ('attack', 'potion') and battle['monster_hp'] > 0:
        monster_dmg = max(1, m['attack'] - player['defense'] + random.randint(-2, 3))
        battle['player_hp'] -= monster_dmg
        log += f"{m['name']} нанёс <b>{monster_dmg}</b> урона\n"

    # ── Death ──
    if battle['player_hp'] <= 0:
        update_player(uid, hp=player['max_hp'])
        context.user_data.pop('battle', None)
        text = f"{log}\n💀 <b>ты погиб!</b>\nHP восстановлено."
        await safe_edit_or_send(query, text, AFTER_BATTLE_BUTTONS)
        return

    # ── Victory ──
    if battle['monster_hp'] <= 0:
        gold = random.randint(*m['gold'])
        exp = m['exp']

        drop_text = ""
        if random.random() < 0.3:
            add_item(uid, 'health_potion', 1)
            drop_text = "\n🧪 выпало зелье здоровья!"

        update_player(uid, hp=battle['player_hp'], gold=player['gold'] + gold, exp=player['exp'] + exp)

        lvl_text = ""
        while level_up_player(uid):
            p = get_player(uid)
            lvl_text += f"\n🎉 <b>УРОВЕНЬ {p['level']}!</b>"

        context.user_data.pop('battle', None)
        text = f"{log}\n🏆 <b>победа!</b>\n+{exp} XP  +{gold} 💰{drop_text}{lvl_text}"
        await safe_edit_or_send(query, text, AFTER_BATTLE_BUTTONS)
        return

    # ── Battle continues ──
    mhp = max(0, battle['monster_hp'])
    php = max(0, battle['player_hp'])
    text = (
        f"{log}\n"
        f"❤️ {m['name']}: {mhp}/{battle['monster_max_hp']}  {hp_bar(mhp, battle['monster_max_hp'])}\n"
        f"❤️ Ты: {php}/{player['max_hp']}  {hp_bar(php, player['max_hp'])}"
    )
    await safe_edit_or_send(query, text, BATTLE_BUTTONS)

# ═══════════════════════════════════════
# Main menu
# ═══════════════════════════════════════
async def main_menu_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data.pop('battle', None)

    player = get_player(query.from_user.id)
    if not player:
        await safe_edit_or_send(query, "нет персонажа. жми /start", None)
        return

    cls = CLASSES[player['class']]
    text = (
        f"🌑 <b>Пепельное Солнце</b>\n\n"
        f"{cls['name']} <b>{player['username']}</b> · Ур. {player['level']}\n"
        f"❤️ {player['hp']}/{player['max_hp']}  ⚔️ {player['attack']}  🛡 {player['defense']}\n"
        f"💰 {player['gold']}  🏆 {player['artifacts']}/3"
    )
    await safe_edit_or_send(query, text, MENU_BUTTONS)

# ═══════════════════════════════════════
# Help
# ═══════════════════════════════════════
async def help_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    text = (
        "❓ <b>Помощь</b>\n\n"
        "🎯 <b>Цель:</b> собери 3 артефакта и победи Короля-Лича\n\n"
        "⚔️ В бой — выбираешь локацию и сражаешься\n"
        "📊 Стата — характеристики\n"
        "🎒 Инвентарь — зелья\n"
        "/reset — сбросить прогресс"
    )
    await safe_edit_or_send(query, text, InlineKeyboardMarkup([
        [InlineKeyboardButton("↩️ Меню", callback_data="main_menu")],
    ]))

# ═══════════════════════════════════════
# /reset
# ═══════════════════════════════════════
async def reset_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.message.from_user.id
    context.user_data.pop('battle', None)
    player = get_player(uid)
    if player:
        reset_player(uid)
        await update.message.reply_text("🔄 прогресс сброшен. жми /start")
    else:
        await update.message.reply_text("у тебя нет персонажа. жми /start")

# ═══════════════════════════════════════
# Catch-all for stale/unknown buttons
# ═══════════════════════════════════════
async def unknown_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("⚠️ кнопка устарела, жми /start", show_alert=False)

# ═══════════════════════════════════════
# Main
# ═══════════════════════════════════════
def main():
    init_db()
    token = os.environ.get("BOT_TOKEN")
    if not token:
        logger.error("BOT_TOKEN not set!")
        exit(1)

    app = Application.builder().token(token).build()

    # Commands
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset_cmd))

    # Callbacks — order matters, specific patterns first
    app.add_handler(CallbackQueryHandler(class_selection, pattern=r"^class_"))
    app.add_handler(CallbackQueryHandler(stats_cb, pattern=r"^stats$"))
    app.add_handler(CallbackQueryHandler(inventory_cb, pattern=r"^inventory$"))
    app.add_handler(CallbackQueryHandler(adventure_cb, pattern=r"^adventure$"))
    app.add_handler(CallbackQueryHandler(locked_cb, pattern=r"^locked_"))
    app.add_handler(CallbackQueryHandler(location_cb, pattern=r"^loc_"))
    app.add_handler(CallbackQueryHandler(battle_cb, pattern=r"^act_"))
    app.add_handler(CallbackQueryHandler(main_menu_cb, pattern=r"^main_menu$"))
    app.add_handler(CallbackQueryHandler(help_cb, pattern=r"^help$"))

    # Catch-all for any unmatched callback
    app.add_handler(CallbackQueryHandler(unknown_cb))

    logger.info("Bot started!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
