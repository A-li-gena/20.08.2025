import os
from aiogram.types import (ReplyKeyboardMarkup, KeyboardButton, 
                          InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo)
from dotenv import load_dotenv

load_dotenv()

# Получаем URL веб-приложения из переменных окружения
WEBAPP_URL = os.getenv('WEBAPP_URL', 'https://yourdomain.com')

def get_main_keyboard():
    """Главная клавиатура с эмодзи и веб-приложением"""
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="🔍 Поиск заданий"),
                KeyboardButton(text="👤 Мой профиль")
            ],
            [
                KeyboardButton(text="📋 Мои заказы"),
                KeyboardButton(text="🔔 Уведомления")
            ],
            [
                KeyboardButton(text="⚙️ Настройки"),
                KeyboardButton(text="💬 Поддержка")
            ],
            [
                # Добавляем кнопку Web App только если URL настроен
                KeyboardButton(
                    text="🌐 Открыть Web-приложение", 
                    web_app=WebAppInfo(url=WEBAPP_URL)
                )
            ] if WEBAPP_URL != 'https://yourdomain.com' else []
        ],
        resize_keyboard=True,
        one_time_keyboard=False
    )
    return keyboard

def get_profile_keyboard():
    """Клавиатура профиля с эмодзи и Web App"""
    buttons = [
        [
            InlineKeyboardButton(text="📝 Редактировать профиль", callback_data="edit_profile")
        ],
        [
            InlineKeyboardButton(text="📊 Статистика", callback_data="statistics")
        ]
    ]
    
    # Добавляем кнопку Web App только если URL настроен
    if WEBAPP_URL != 'https://yourdomain.com':
        buttons.append([
            InlineKeyboardButton(
                text="🌐 Открыть в Web App", 
                web_app=WebAppInfo(url=f"{WEBAPP_URL}?page=profile")
            )
        ])
    
    buttons.append([
        InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")
    ])
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    return keyboard

def get_task_keyboard(task_id):
    """Клавиатура для задания"""
    buttons = [
        [
            InlineKeyboardButton(text="✅ Откликнуться", callback_data=f"respond_{task_id}")
        ],
        [
            InlineKeyboardButton(text="📞 Связаться", callback_data=f"contact_{task_id}"),
            InlineKeyboardButton(text="❤️ В избранное", callback_data=f"favorite_{task_id}")
        ]
    ]
    
    # Добавляем кнопку Web App только если URL настроен
    if WEBAPP_URL != 'https://yourdomain.com':
        buttons.append([
            InlineKeyboardButton(
                text="🌐 Открыть в Web App", 
                web_app=WebAppInfo(url=f"{WEBAPP_URL}?task={task_id}")
            )
        ])
    
    buttons.append([
        InlineKeyboardButton(text="🔙 Назад к списку", callback_data="back_to_tasks")
    ])
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    return keyboard

def get_tasks_navigation(page=0, total_pages=1):
    """Навигация по заданиям"""
    buttons = []
    
    # Кнопки навигации
    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton(text="⬅️", callback_data=f"tasks_page_{page-1}"))
    
    nav_buttons.append(InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data="current_page"))
    
    if page < total_pages - 1:
        nav_buttons.append(InlineKeyboardButton(text="➡️", callback_data=f"tasks_page_{page+1}"))
    
    if nav_buttons:
        buttons.append(nav_buttons)
    
    # Добавляем кнопку Web App только если URL настроен
    if WEBAPP_URL != 'https://yourdomain.com':
        buttons.append([
            InlineKeyboardButton(
                text="🌐 Открыть в Web App", 
                web_app=WebAppInfo(url=f"{WEBAPP_URL}?page=tasks")
            )
        ])
    
    # Кнопка обновления
    buttons.append([InlineKeyboardButton(text="🔄 Обновить", callback_data="refresh_tasks")])
    
    # Кнопка назад
    buttons.append([InlineKeyboardButton(text="🔙 Главное меню", callback_data="back_to_main")])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_settings_keyboard():
    """Клавиатура настроек"""
    buttons = [
        [
            InlineKeyboardButton(text="🔔 Уведомления", callback_data="toggle_notifications")
        ],
        [
            InlineKeyboardButton(text="🌍 Регион поиска", callback_data="change_region")
        ],
        [
            InlineKeyboardButton(text="💰 Фильтр по цене", callback_data="price_filter")
        ]
    ]
    
    # Добавляем кнопку Web App только если URL настроен
    if WEBAPP_URL != 'https://yourdomain.com':
        buttons.append([
            InlineKeyboardButton(
                text="🌐 Настройки в Web App", 
                web_app=WebAppInfo(url=f"{WEBAPP_URL}?page=settings")
            )
        ])
    
    buttons.append([
        InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")
    ])
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    return keyboard

def get_back_keyboard():
    """Простая кнопка назад"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")]
        ]
    )
    return keyboard