from aiogram.types import (ReplyKeyboardMarkup, KeyboardButton, 
                          InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo)

def get_main_keyboard():
    """Главная клавиатура с эмодзи (задача 15)"""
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
                # Добавляем кнопку Web App
                KeyboardButton(
                    text="🌐 Открыть Web-приложение", 
                    web_app=WebAppInfo(url="https://your-ngrok-url.ngrok.io")  # Замените на ваш URL
                )
            ]
        ],
        resize_keyboard=True,
        one_time_keyboard=False
    )
    return keyboard

def get_profile_keyboard():
    """Клавиатура профиля с эмодзи и Web App"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📝 Редактировать профиль", callback_data="edit_profile")
            ],
            [
                InlineKeyboardButton(text="📊 Статистика", callback_data="statistics")
            ],
            [
                InlineKeyboardButton(
                    text="🌐 Открыть в Web App", 
                    web_app=WebAppInfo(url="https://your-ngrok-url.ngrok.io")  # Замените на ваш URL
                )
            ],
            [
                InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")
            ]
        ]
    )
    return keyboard

def get_task_keyboard(task_id):
    """Клавиатура для задания"""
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
                InlineKeyboardButton(
                    text="🌐 Открыть в Web App", 
                    web_app=WebAppInfo(url=f"https://your-ngrok-url.ngrok.io?task={task_id}")
                )
            ],
            [
                InlineKeyboardButton(text="🔙 Назад к списку", callback_data="back_to_tasks")
            ]
        ]
    )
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
    
    # Кнопка Web App
    buttons.append([
        InlineKeyboardButton(
            text="🌐 Открыть в Web App", 
            web_app=WebAppInfo(url="https://your-ngrok-url.ngrok.io")
        )
    ])
    
    # Кнопка обновления
    buttons.append([InlineKeyboardButton(text="🔄 Обновить", callback_data="refresh_tasks")])
    
    # Кнопка назад
    buttons.append([InlineKeyboardButton(text="🔙 Главное меню", callback_data="back_to_main")])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_settings_keyboard():
    """Клавиатура настроек"""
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
                InlineKeyboardButton(
                    text="🌐 Настройки в Web App", 
                    web_app=WebAppInfo(url="https://your-ngrok-url.ngrok.io?page=settings")
                )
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
