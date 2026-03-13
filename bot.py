#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fantasy RPG Telegram Bot - Version 3.0
"Мир Пепельного Солнца" - A dark fantasy RPG with deep lore, atmospheric gameplay, and visual assets.
"""

import logging
from database import init_db, create_player, get_player, update_player, level_up_player, get_inventory, add_item, remove_item, reset_player, DB_NAME
import random
import os
from datetime import datetime
from typing import Dict, List, Tuple, Optional

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton, InputFile
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, ConversationHandler
from telegram.constants import ChatAction
from telegram.error import TelegramError

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════════════════════
# IMAGE PATHS
# ═══════════════════════════════════════════════════════════════════════════════

IMAGES = {
    'main_menu': 'images/main_menu.jpg',
    'class_warrior': 'images/class_warrior.jpg',
    'class_mage': 'images/class_mage.jpg',
    'class_ranger': 'images/class_ranger.jpg',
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

# ═══════════════════════════════════════════════════════════════════════════════
# GAME CONSTANTS & LORE
# ═══════════════════════════════════════════════════════════════════════════════

GAME_LORE = {
    'title': '🌑 МИР ПЕПЕЛЬНОГО СОЛНЦА 🌑',
    'intro': (
        '═══════════════════════════════════════════════════════════\n'
        '🌑 МИР ПЕПЕЛЬНОГО СОЛНЦА 🌑\n'
        '═══════════════════════════════════════════════════════════\n\n'
        'Мир, некогда залитый светом Солнечного Ордена, теперь погружен\n'
        'в вечную тьму и отчаяние. Король-Лич Азатот восстал из глубин\n'
        'Забытых Катакомб и обрушил свою нечестивую армию на земли живых.\n\n'
        '⚰️ Солнечный Орден пал. Его храмы разрушены. Рыцари обращены\n'
        'в бездушных прислужников тьмы.\n\n'
        '⚔️ Ты — последний из рода Древних Защитников. Пробуждаешься\n'
        'в руинах своего дома, неся в себе искру надежды и древнее\n'
        'пророчество.\n\n'
        '🔮 Предназначение: собрать Артефакты Света и победить\n'
        'Короля-Лича, чтобы вернуть свет в мир.\n'
        '═══════════════════════════════════════════════════════════'
    )
}

CLASSES = {
    'warrior': {
        'hp': 120,
        'attack': 15,
        'defense': 10,
        'name': '⚔️ ВОИН',
        'description': (
            'Боец, закаленный в боях. Высокая защита и HP.\n'
            'Идеален для новичков. Медленнее наносит урон,\n'
            'но может выдержать больше ударов.'
        ),
        'image': 'class_warrior'
    },
    'mage': {
        'hp': 80,
        'attack': 20,
        'defense': 5,
        'name': '🔮 МАГ',
        'description': (
            'Повелитель магии. Наносит огромный урон.\n'
            'Но уязвим к атакам. Для опытных игроков.\n'
            'Магия света против тьмы — твое оружие.'
        ),
        'image': 'class_mage'
    },
    'archer': {
        'hp': 100,
        'attack': 18,
        'defense': 8,
        'name': '🏹 ЛУЧНИК',
        'description': (
            'Ловкий стрелок. Баланс между атакой и защитой.\n'
            'Стабильный класс для среднего уровня.\n'
            'Точные выстрелы света пронзают тьму.'
        ),
        'image': 'class_ranger'
    }
}

LOCATIONS = {
    'ruins': {
        'name': '🏚️ РУИНЫ ЗАБЫТОГО ГОРОДА',
        'description': (
            '═══════════════════════════════════════════════════════════\n'
            '🏚️ РУИНЫ ЗАБЫТОГО ГОРОДА\n'
            '═══════════════════════════════════════════════════════════\n\n'
            'Место, где ты пробудился. Разрушенные дома, поросшие мхом\n'
            'улицы, призраки прошлого. Здесь ты делаешь первые шаги,\n'
            'находишь первое оружие и узнаешь о своем предназначении.\n\n'
            '💀 Враги: Ожившие скелеты, слабые призраки, зомби\n'
            '⭐ Опыт: 30-50 за врага\n'
            '💰 Золото: 10-20 за врага\n'
            '═══════════════════════════════════════════════════════════'
        ),
        'monsters': ['skeleton', 'zombie'],
        'image': 'location_ruins'
    },
    'forest': {
        'name': '🌲 ШЕПЧУЩИЙ ЛЕС',
        'description': (
            '═══════════════════════════════════════════════════════════\n'
            '🌲 ШЕПЧУЩИЙ ЛЕС\n'
            '═══════════════════════════════════════════════════════════\n\n'
            'Дремучий лес, где деревья шепчут древние тайны. Здесь\n'
            'обитают дикие звери, мутировавшие под влиянием тьмы,\n'
            'и бандиты, скрывающиеся от армии Лича.\n\n'
            '⚠️ Враги: Волки-тени, пауки-мутанты, бандиты\n'
            '⭐ Опыт: 50-80 за врага\n'
            '💰 Золото: 20-40 за врага\n'
            '🎁 Артефакт: Амулет Рассвета (спрятан в лесу)\n'
            '═══════════════════════════════════════════════════════════'
        ),
        'monsters': ['shadow_wolf', 'bandit', 'forest_spirit'],
        'image': 'location_forest'
    },
    'mountains': {
        'name': '⛰️ ГОРЫ СКОРБИ',
        'description': (
            '═══════════════════════════════════════════════════════════\n'
            '⛰️ ГОРЫ СКОРБИ\n'
            '═══════════════════════════════════════════════════════════\n\n'
            'Высокие, заснеженные горы, где дуют ледяные ветры.\n'
            'Здесь находятся заброшенные гномьи шахты, где спрятан\n'
            'могущественный артефакт. Горы кишат опасными существами.\n\n'
            '⚠️ Враги: Горные тролли, ледяные элементали, гарпии\n'
            '⭐ Опыт: 100-150 за врага\n'
            '💰 Золото: 40-80 за врага\n'
            '🎁 Артефакт: Меч Зари (спрятан в шахтах)\n'
            '═══════════════════════════════════════════════════════════'
        ),
        'monsters': ['mountain_troll', 'ice_elemental', 'dwarf_guardian'],
        'image': 'location_castle'
    },
    'catacombs': {
        'name': '🏰 ЗАБЫТЫЕ КАТАКОМБЫ',
        'description': (
            '═══════════════════════════════════════════════════════════\n'
            '🏰 ЗАБЫТЫЕ КАТАКОМБЫ\n'
            '═══════════════════════════════════════════════════════════\n\n'
            'Древние подземелья, где был запечатан Азатот. Это место\n'
            'пропитано темной магией и кишит самыми опасными существами.\n'
            'Здесь ты должен собрать последние артефакты и сразиться\n'
            'с Королем-Личом.\n\n'
            '⚠️ Враги: Рыцари Смерти, личи, големы из костей\n'
            '⭐ Опыт: 200-300 за врага\n'
            '💰 Золото: 100-200 за врага\n'
            '🎁 Артефакт: Щит Небес (финальный артефакт)\n'
            '💀 ФИНАЛЬНЫЙ БОЙ: Король-Лич Азатот\n'
            '═══════════════════════════════════════════════════════════'
        ),
        'monsters': ['death_knight', 'lich', 'lich_general', 'lich_king'],
        'image': 'location_dungeon'
    }
}

MONSTERS = {
    'skeleton': {
        'hp': 25,
        'attack': 7,
        'defense': 2,
        'exp': 30,
        'name': '💀 Ожившый скелет',
        'description': 'Древний скелет, оживленный темной магией. Слаб, но опасен в группах.',
        'image': 'enemy_skeleton'
    },
    'zombie': {
        'hp': 35,
        'attack': 9,
        'defense': 3,
        'exp': 40,
        'name': '🧟 Зомби',
        'description': 'Труп, восставший из могилы. Медленный, но живучий враг.',
        'image': 'enemy_skeleton'
    },
    'shadow_wolf': {
        'hp': 45,
        'attack': 12,
        'defense': 4,
        'exp': 60,
        'name': '🐺 Волк-тень',
        'description': 'Дикий волк, мутировавший под влиянием тьмы. Быстрый и опасный.',
        'image': 'enemy_dark_knight'
    },
    'bandit': {
        'hp': 50,
        'attack': 13,
        'defense': 5,
        'exp': 70,
        'name': '🗡️ Бандит',
        'description': 'Отчаянный разбойник, служащий Королю-Личу. Хитрый и жестокий.',
        'image': 'enemy_dark_knight'
    },
    'mountain_troll': {
        'hp': 80,
        'attack': 15,
        'defense': 6,
        'exp': 120,
        'name': '🗻 Горный тролль',
        'description': 'Огромное существо из гор. Медленное, но наносит сокрушительный урон.',
        'image': 'enemy_necromancer'
    },
    'ice_elemental': {
        'hp': 70,
        'attack': 14,
        'defense': 7,
        'exp': 110,
        'name': '❄️ Ледяной элементаль',
        'description': 'Дух льда и холода. Может заморозить врага и замедлить его.',
        'image': 'enemy_necromancer'
    },
    'death_knight': {
        'hp': 120,
        'attack': 18,
        'defense': 8,
        'exp': 200,
        'name': '💀 Рыцарь Смерти',
        'description': 'Павший рыцарь Солнечного Ордена, обращенный в слугу Лича.',
        'image': 'enemy_dark_knight'
    },
    'lich': {
        'hp': 100,
        'attack': 16,
        'defense': 6,
        'exp': 180,
        'name': '🧙 Лич',
        'description': 'Древний некромант, служащий Королю-Личу. Владеет темной магией.',
        'image': 'enemy_necromancer'
    },
    'forest_spirit': {
        'hp': 70,
        'attack': 15,
        'defense': 5,
        'exp': 100,
        'name': '🌳 Лесной Дух',
        'description': 'Древний дух леса, искаженный тьмой. Охраняет Амулет Рассвета.',
        'image': 'enemy_necromancer'
    },
    'dwarf_guardian': {
        'hp': 100,
        'attack': 18,
        'defense': 8,
        'exp': 150,
        'name': '⛏️ Гномий Страж',
        'description': 'Каменный страж, охраняющий Меч Зари в гномьих шахтах.',
        'image': 'enemy_dark_knight'
    },
    'lich_general': {
        'hp': 150,
        'attack': 20,
        'defense': 10,
        'exp': 250,
        'name': '💀 Лич-Генерал',
        'description': 'Могущественный лич, один из генералов Короля-Лича. Охраняет Щит Небес.',
        'image': 'enemy_necromancer'
    },
    'lich_king': {
        'hp': 300,
        'attack': 25,
        'defense': 12,
        'exp': 1000,
        'name': '👑 КОРОЛЬ-ЛИЧ АЗАТОТ',
        'description': (
            'Могущественный некромант, чья жажда власти привела к падению мира.\n'
            'Его цель — полное порабощение всех живых существ.\n'
            'ФИНАЛЬНЫЙ БОСС. Победа над ним вернет свет в мир.'
        ),
        'image': 'boss_lich_king'
    }
}

ITEMS = {
    'health_potion': {
        'name': '🧪 Зелье здоровья',
        'description': 'Восстанавливает 50 HP',
        'effect': 'heal',
        'value': 50,
        'price': 30
    },
    'mana_potion': {
        'name': '💫 Зелье маны',
        'description': 'Восстанавливает магическую энергию.',
        'effect': 'mana',
        'value': 30,
        'price': 40
    }
}

# ═══════════════════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════════

def get_image_path(image_key: str) -> Optional[str]:
    """Get the absolute path for an image, return None if not found."""
    path = IMAGES.get(image_key)
    if path and os.path.exists(path):
        return path
    logger.warning(f"Image not found for key: {image_key}")
    return None

def calculate_damage(attack: int, defense: int) -> int:
    """Calculate damage dealt."""
    return max(1, attack - defense)

# ═══════════════════════════════════════════════════════════════════════════════
# TELEGRAM COMMAND & CALLBACK HANDLERS
# ═══════════════════════════════════════════════════════════════════════════════

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start the bot and show the main menu or class selection."""
    user_id = update.message.from_user.id
    username = update.message.from_user.username or update.message.from_user.first_name
    
    player = get_player(user_id)
    
    if player:
        # Returning player
        main_menu_text = (
            f"╔════════════════════════════════════════╗\n"
            f"║ 🌑 МИР ПЕПЕЛЬНОГО СОЛНЦА 🌑           ║\n"
            f"║ Добро пожаловать обратно, {username}!  ║\n"
            f"╚════════════════════════════════════════╝\n\n"
            f"Ты — {CLASSES[player['class']]['name']}\n"
            f"Уровень: {player['level']} | Опыт: {player['exp']}\n"
            f"❤️ HP: {player['hp']}/{player['max_hp']}\n"
            f"💰 Золото: {player['gold']}\n"
            f"🎁 Артефактов: {player['artifacts']}/3\n\n"
            f"Выбери действие:"
        )
        
        image_path = get_image_path('main_menu')
        if image_path:
            with open(image_path, 'rb') as photo:
                await update.message.reply_photo(
                    photo=photo,
                    caption=main_menu_text,
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("📊 Статистика", callback_data="stats")],
                        [InlineKeyboardButton("🎒 Инвентарь", callback_data="inventory")],
                        [InlineKeyboardButton("⚔️ Приключение", callback_data="adventure")],
                        [InlineKeyboardButton("❓ Помощь", callback_data="help")],
                    ])
                )
        else:
            await update.message.reply_text(
                main_menu_text,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("📊 Статистика", callback_data="stats")],
                    [InlineKeyboardButton("🎒 Инвентарь", callback_data="inventory")],
                    [InlineKeyboardButton("⚔️ Приключение", callback_data="adventure")],
                    [InlineKeyboardButton("❓ Помощь", callback_data="help")],
                ])
            )
    else:
        # New player - show intro and class selection
        await update.message.reply_text(GAME_LORE['intro'])
        
        class_selection_text = (
            "═══════════════════════════════════════════════════════════\n"
            "🎮 ВЫБЕРИ СВОЙ КЛАСС\n"
            "═══════════════════════════════════════════════════════════\n\n"
            f"⚔️ ВОИН\n{CLASSES['warrior']['description']}\n"
            f"HP: {CLASSES['warrior']['hp']} | ATK: {CLASSES['warrior']['attack']} | DEF: {CLASSES['warrior']['defense']}\n\n"
            f"🔮 МАГ\n{CLASSES['mage']['description']}\n"
            f"HP: {CLASSES['mage']['hp']} | ATK: {CLASSES['mage']['attack']} | DEF: {CLASSES['mage']['defense']}\n\n"
            f"🏹 ЛУЧНИК\n{CLASSES['archer']['description']}\n"
            f"HP: {CLASSES['archer']['hp']} | ATK: {CLASSES['archer']['attack']} | DEF: {CLASSES['archer']['defense']}\n"
            "═══════════════════════════════════════════════════════════"
        )
        
        await update.message.reply_text(
            class_selection_text,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⚔️ Воин", callback_data="class_warrior")],
                [InlineKeyboardButton("🔮 Маг", callback_data="class_mage")],
                [InlineKeyboardButton("🏹 Лучник", callback_data="class_archer")],
            ])
        )

async def class_selection_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle class selection."""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    username = query.from_user.username or query.from_user.first_name
    
    class_map = {
        'class_warrior': 'warrior',
        'class_mage': 'mage',
        'class_archer': 'archer'
    }
    
    selected_class = class_map[query.data]
    create_player(user_id, username, selected_class, CLASSES)
    
    class_info = CLASSES[selected_class]
    
    creation_text = (
        f"═══════════════════════════════════════════════════════════\n"
        f"✨ ПЕРСОНАЖ СОЗДАН ✨\n"
        f"═══════════════════════════════════════════════════════════\n\n"
        f"Класс: {class_info['name']}\n\n"
        f"Твои начальные характеристики:\n"
        f"❤️ HP: {class_info['hp']}\n"
        f"⚔️ Атака: {class_info['attack']}\n"
        f"🛡️ Защита: {class_info['defense']}\n\n"
        f"📜 Ты пробуждаешься в руинах своего дома. Вокруг только\n"
        f"разрушение и тьма. Старый Мудрец Элрик зовет тебя...\n\n"
        f"🎮 Начни приключение, чтобы встретить его!\n"
        f"═══════════════════════════════════════════════════════════"
    )
    
    image_path = get_image_path(class_info['image'])
    if image_path:
        with open(image_path, 'rb') as photo:
            await query.message.reply_photo(
                photo=photo,
                caption=creation_text,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("⚔️ Начать приключение", callback_data="adventure")],
                    [InlineKeyboardButton("📊 Мои статистики", callback_data="stats")],
                ])
            )
    else:
        await query.edit_message_text(
            creation_text,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⚔️ Начать приключение", callback_data="adventure")],
                [InlineKeyboardButton("📊 Мои статистики", callback_data="stats")],
            ])
        )

async def stats_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show player stats."""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    player = get_player(user_id)
    
    if not player:
        await query.edit_message_text("Персонаж не найден!")
        return
    
    exp_needed = 100 * player['level']
    exp_progress = (player['exp'] / exp_needed * 100) if exp_needed > 0 else 0
    
    stats_text = (
        f"╔════════════════════════════════════════╗\n"
        f"║ 📊 СТАТИСТИКА ПЕРСОНАЖА               ║\n"
        f"╚════════════════════════════════════════╝\n\n"
        f"Имя: {player['username']}\n"
        f"Класс: {CLASSES[player['class']]['name']}\n\n"
        f"📈 Уровень: {player['level']}\n"
        f"⭐ Опыт: {player['exp']}/{exp_needed} ({exp_progress:.0f}%)\n\n"
        f"❤️ HP: {player['hp']}/{player['max_hp']}\n"
        f"⚔️ Атака: {player['attack']}\n"
        f"🛡️ Защита: {player['defense']}\n"
        f"💰 Золото: {player['gold']}\n"
        f"🎁 Артефактов собрано: {player['artifacts']}/3\n"
        f"═══════════════════════════════════════════════════════════"
    )
    
    await query.edit_message_text(
        stats_text,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🎒 Инвентарь", callback_data="inventory")],
            [InlineKeyboardButton("⚔️ Приключение", callback_data="adventure")],
            [InlineKeyboardButton("↩️ Назад", callback_data="main_menu")],
        ])
    )

async def inventory_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show inventory."""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    player = get_player(user_id)
    
    if not player:
        await query.edit_message_text("Персонаж не найден!")
        return
    
    inventory = get_inventory(user_id)
    
    if not inventory:
        inv_text = "🎒 Твой инвентарь пуст!"
    else:
        inv_text = "╔════════════════════════════════════════╗\n║ 🎒 ИНВЕНТАРЬ                         ║\n╚════════════════════════════════════════╝\n\n"
        for item_id, quantity in inventory.items():
            if item_id in ITEMS:
                inv_text += f"{ITEMS[item_id]['name']} x{quantity}\n"
    
    await query.edit_message_text(
        inv_text,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("📊 Статистика", callback_data="stats")],
            [InlineKeyboardButton("⚔️ Приключение", callback_data="adventure")],
            [InlineKeyboardButton("↩️ Назад", callback_data="main_menu")],
        ])
    )

async def adventure_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start adventure."""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    player = get_player(user_id)
    
    if not player:
        await query.edit_message_text("Персонаж не найден!")
        return
    
    adventure_text = (
        "═══════════════════════════════════════════════════════════\n"
        "⚔️ ВЫБЕРИ ЛОКАЦИЮ\n"
        "═══════════════════════════════════════════════════════════\n\n"
        "🏚️ Руины Забытого Города - Начало пути (Уровень 1)\n"
        "🌲 Шепчущий Лес - Первое испытание (Уровень 5+)\n"
        "⛰️ Горы Скорби - Опасные вершины (Уровень 10+)\n"
        "🏰 Забытые Катакомбы - Финальное сражение (Уровень 15+)\n"
        "═══════════════════════════════════════════════════════════"
    )
    
    await query.edit_message_text(
        adventure_text,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🏚️ Руины", callback_data="location_ruins")],
            [InlineKeyboardButton("🌲 Лес", callback_data="location_forest")],
            [InlineKeyboardButton("⛰️ Горы", callback_data="location_mountains")],
            [InlineKeyboardButton("🏰 Катакомбы", callback_data="location_catacombs")],
            [InlineKeyboardButton("↩️ Назад", callback_data="main_menu")],
        ])
    )

async def location_selection_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle location selection."""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    player = get_player(user_id)
    
    if not player:
        await query.edit_message_text("Персонаж не найден!")
        return
    
    location_map = {
        'location_ruins': 'ruins',
        'location_forest': 'forest',
        'location_mountains': 'mountains',
        'location_catacombs': 'catacombs'
    }
    
    location_id = location_map[query.data]
    location = LOCATIONS[location_id]
    
    # Random monster encounter
    monster_type = random.choice(location['monsters'])
    monster = MONSTERS[monster_type]
    
    context.user_data['current_battle'] = {
        'monster_type': monster_type,
        'player_hp': player['hp'],
        'monster_hp': monster['hp'],
        'monster_max_hp': monster['hp'],
        'location': location_id
    }
    
    battle_text = (
        f"⚔️ БОЕВОЕ СТОЛКНОВЕНИЕ!\n\n"
        f"Ты встретил: {monster['name']}\n"
        f"{monster['description']}\n\n"
        f"Твой HP: {player['hp']}/{player['max_hp']}\n"
        f"HP врага: {monster['hp']}\n"
        f"═══════════════════════════════════════════════════════════"
    )
    
    image_path = get_image_path('battle_arena')
    if image_path:
        with open(image_path, 'rb') as photo:
            await query.message.reply_photo(
                photo=photo,
                caption=battle_text,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("⚔️ Атаковать", callback_data="battle_attack")],
                    [InlineKeyboardButton("🛡️ Защищаться", callback_data="battle_defend")],
                    [InlineKeyboardButton("🧪 Зелье здоровья", callback_data="battle_potion")],
                    [InlineKeyboardButton("🏃 Убежать", callback_data="battle_flee")],
                ])
            )
    else:
        await query.edit_message_text(
            battle_text,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⚔️ Атаковать", callback_data="battle_attack")],
                [InlineKeyboardButton("🛡️ Защищаться", callback_data="battle_defend")],
                [InlineKeyboardButton("🧪 Зелье здоровья", callback_data="battle_potion")],
                [InlineKeyboardButton("🏃 Убежать", callback_data="battle_flee")],
            ])
        )

async def battle_action_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle battle actions."""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    player = get_player(user_id)
    battle = context.user_data.get('current_battle')
    
    if not player or not battle:
        await query.edit_message_text("Ошибка боя!")
        return
    
    action = query.data
    monster = MONSTERS[battle['monster_type']]
    
    # Player action
    if action == 'battle_attack':
        damage = calculate_damage(player['attack'], monster['defense'])
        battle['monster_hp'] -= damage
        action_text = f"⚔️ Ты нанес {damage} урона!\n"
    
    elif action == 'battle_defend':
        damage = calculate_damage(monster['attack'], player['defense'] + 5)
        battle['player_hp'] -= damage
        action_text = f"🛡️ Ты защищался и получил {damage} урона.\n"
    
    elif action == 'battle_potion':
        inventory = get_inventory(user_id)
        if inventory.get('health_potion', 0) > 0:
            heal_amount = 50
            battle['player_hp'] = min(battle['player_hp'] + heal_amount, player['max_hp'])
            remove_item(user_id, 'health_potion', 1)
            action_text = f"🧪 Ты использовал зелье здоровья и восстановил {heal_amount} HP!\n"
        else:
            action_text = "❌ У тебя нет зелий здоровья!\n"
    
    elif action == 'battle_flee':
        if random.random() < 0.4:
            await query.edit_message_text(
                "🏃 Ты успешно убежал из боя!\n\n"
                "Выбери локацию для исследования:",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🏚️ Руины", callback_data="location_ruins")],
                    [InlineKeyboardButton("🌲 Лес", callback_data="location_forest")],
                    [InlineKeyboardButton("⛰️ Горы", callback_data="location_mountains")],
                    [InlineKeyboardButton("🏰 Катакомбы", callback_data="location_catacombs")],
                ])
            )
            return
        else:
            damage = calculate_damage(monster['attack'], player['defense'])
            battle['player_hp'] -= damage
            action_text = f"❌ Не удалось убежать! Враг нанес {damage} урона!\n"
    
    # Monster counter-attack
    if action not in ['battle_potion', 'battle_flee']:
        if battle['monster_hp'] > 0:
            monster_damage = calculate_damage(monster['attack'], player['defense'])
            battle['player_hp'] -= monster_damage
            action_text += f"{monster['name']} нанес {monster_damage} урона!\n"
    
    # Check battle status
    battle_text = action_text + "\n"
    battle_text += f"Твой HP: {max(0, battle['player_hp'])}/{player['max_hp']}\n"
    battle_text += f"HP врага: {max(0, battle['monster_hp'])}/{battle['monster_max_hp']}\n\n"
    
    if battle['player_hp'] <= 0:
        # Player defeated
        update_player(user_id, hp=player['max_hp'])
        battle_text += "💀 Ты был побежден! Ты возвращаешься в город с раны."
        await query.edit_message_text(
            battle_text,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⚔️ Приключение", callback_data="adventure")],
                [InlineKeyboardButton("📊 Статистика", callback_data="stats")],
            ])
        )
    
    elif battle['monster_hp'] <= 0:
        # Monster defeated
        exp_gain = monster['exp']
        gold_gain = random.randint(10, 30)
        new_exp = player['exp'] + exp_gain
        new_gold = player['gold'] + gold_gain
        
        update_player(user_id, exp=new_exp, gold=new_gold, hp=battle['player_hp'])
        
        battle_text += f"🎉 Ты победил {monster['name']}!\n"
        battle_text += f"⭐ Получено опыта: +{exp_gain}\n"
        battle_text += f"💰 Получено золота: +{gold_gain}\n"
        
        # Check for level up
        player = get_player(user_id)
        level_up_text = ""
        while level_up_player(user_id):
            player = get_player(user_id)
            level_up_text += f"\n🎊 ПОВЫШЕНИЕ УРОВНЯ! Теперь ты уровня {player['level']}!\n"
            level_up_text += f"❤️ Max HP: +20 (теперь {player['max_hp']})\n"
            level_up_text += f"⚔️ Атака: +3 (теперь {player['attack']})\n"
            level_up_text += f"🛡️ Защита: +2 (теперь {player['defense']})\n"
        
        battle_text += level_up_text
        
        await query.edit_message_text(
            battle_text,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⚔️ Приключение", callback_data="adventure")],
                [InlineKeyboardButton("📊 Статистика", callback_data="stats")],
            ])
        )
    
    else:
        # Battle continues
        await query.edit_message_text(
            battle_text,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⚔️ Атаковать", callback_data="battle_attack")],
                [InlineKeyboardButton("🛡️ Защищаться", callback_data="battle_defend")],
                [InlineKeyboardButton("🧪 Зелье здоровья", callback_data="battle_potion")],
                [InlineKeyboardButton("🏃 Убежать", callback_data="battle_flee")],
            ])
        )

async def main_menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Return to main menu."""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    player = get_player(user_id)
    
    if not player:
        await query.edit_message_text("Персонаж не найден!")
        return
    
    main_menu_text = (
        f"╔════════════════════════════════════════╗\n"
        f"║ 🌑 МИР ПЕПЕЛЬНОГО СОЛНЦА 🌑           ║\n"
        f"╚════════════════════════════════════════╝\n\n"
        f"Ты — {CLASSES[player['class']]['name']}\n"
        f"Уровень: {player['level']} | Опыт: {player['exp']}\n"
        f"❤️ HP: {player['hp']}/{player['max_hp']}\n"
        f"💰 Золото: {player['gold']}\n"
        f"🎁 Артефактов: {player['artifacts']}/3\n\n"
        f"Выбери действие:"
    )
    
    await query.edit_message_text(
        main_menu_text,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("📊 Статистика", callback_data="stats")],
            [InlineKeyboardButton("🎒 Инвентарь", callback_data="inventory")],
            [InlineKeyboardButton("⚔️ Приключение", callback_data="adventure")],
            [InlineKeyboardButton("❓ Помощь", callback_data="help")],
        ])
    )

async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Reset player progress."""
    user_id = update.message.from_user.id
    reset_player(user_id)
    await update.message.reply_text("Твой прогресс был сброшен. Начни новую игру с /start")

async def help_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show help."""
    query = update.callback_query
    await query.answer()
    
    help_text = (
        "═══════════════════════════════════════════════════════════\n"
        "❓ СПРАВКА ПО ИГРЕ\n"
        "═══════════════════════════════════════════════════════════\n\n"
        "🎮 КОМАНДЫ:\n"
        "/start - Начать игру\n"
        "/stats - Статистика\n"
        "/inventory - Инвентарь\n"
        "/adventure - Приключение\n"
        "/reset - Сбросить прогресс\n\n"
        "⚔️ КЛАССЫ:\n"
        "• Воин - Высокое HP и защита\n"
        "• Маг - Высокая атака, низкая защита\n"
        "• Лучник - Баланс\n\n"
        "🎯 ЦЕЛЬ:\n"
        "Собрать 3 Артефакта Света и победить Короля-Лича!\n"
        "═══════════════════════════════════════════════════════════"
    )
    
    await query.edit_message_text(
        help_text,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("↩️ Назад", callback_data="main_menu")],
        ])
    )

def main():
    """Start the bot."""
    init_db()
    
    BOT_TOKEN = os.environ.get("BOT_TOKEN")
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN environment variable not set.")
        exit(1)
    app = Application.builder().token(BOT_TOKEN).build()
    
    # Command handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    
    # Callback handlers
    app.add_handler(CallbackQueryHandler(class_selection_callback, pattern="^class_"))
    app.add_handler(CallbackQueryHandler(stats_callback, pattern="^stats$"))
    app.add_handler(CallbackQueryHandler(inventory_callback, pattern="^inventory$"))
    app.add_handler(CallbackQueryHandler(adventure_callback, pattern="^adventure$"))
    app.add_handler(CallbackQueryHandler(location_selection_callback, pattern="^location_"))
    app.add_handler(CallbackQueryHandler(battle_action_callback, pattern="^battle_"))
    app.add_handler(CallbackQueryHandler(main_menu_callback, pattern="^main_menu$"))
    app.add_handler(CallbackQueryHandler(help_callback, pattern="^help$"))
    
    logger.info("Bot started!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
