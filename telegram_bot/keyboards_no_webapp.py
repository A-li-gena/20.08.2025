from aiogram.types import (ReplyKeyboardMarkup, KeyboardButton, 
                          InlineKeyboardMarkup, InlineKeyboardButton)

def get_main_keyboard():
    """Главная клавиатура без веб-приложения"""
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
            ]
        ],
        resize_keyboard=True,
        one_time_keyboard=False
    )
    return keyboard

def get_profile_keyboard():
    """Клавиатура профиля без веб-приложения"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📝 Редактировать профиль", callback_data="edit_profile")
            ],
            [
                InlineKeyboardButton(text="📊 Статистика", callback_data="statistics")
            ],
            [
                InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")
            ]
        ]
    )
    return keyboard

def get_task_keyboard(task_id):
    """Клавиатура для задания без веб-приложения"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Откликнуться", callback_data=f"respond_{task_id}")
            ],
            [
                InlineKeyboardButton(text="📞 Связаться", callback_data=f"contact_{task_id}"),
                InlineKeyboardButton(text="❤️ В избранное", callback_data=f"favorite_{task_id}")
            ],
            [
                InlineKeyboardButton(text="🔙 Назад к списку", callback_data="back_to_tasks")
            ]
        ]
    )
    return keyboard

def get_tasks_navigation(page=0, total_pages=1):
    """Навигация по заданиям без веб-приложения"""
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
    
    # Кнопка обновления
    buttons.append([InlineKeyboardButton(text="🔄 Обновить", callback_data="refresh_tasks")])
    
    # Кнопка назад
    buttons.append([InlineKeyboardButton(text="🔙 Главное меню", callback_data="back_to_main")])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_settings_keyboard():
    """Клавиатура настроек без веб-приложения"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🔔 Уведомления", callback_data="toggle_notifications")
            ],
            [
                InlineKeyboardButton(text="🌍 Регион поиска", callback_data="change_region")
            ],
            [
                InlineKeyboardButton(text="💰 Фильтр по цене", callback_data="price_filter")
            ],
            [
                InlineKeyboardButton(text="📱 Контакты", callback_data="edit_contacts")
            ],
            [
                InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")
            ]
        ]
    )
    return keyboard

def get_back_keyboard():
    """Простая кнопка назад"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")]
        ]
    )
    return keyboard