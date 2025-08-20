from aiogram.types import (ReplyKeyboardMarkup, KeyboardButton, 
                         InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo)
from datetime import datetime, timedelta
import calendar

def get_main_keyboard():
    """Главная клавиатура с эмодзи"""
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
                KeyboardButton(text="📅 Напоминания"),
                KeyboardButton(text="🏖️ Отпуск")
            ]
        ],
        resize_keyboard=True,
        one_time_keyboard=False
    )
    return keyboard

def get_admin_keyboard():
    """Клавиатура для админов"""
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="📋 Модерация заданий"),
                KeyboardButton(text="👥 Пользователи")
            ],
            [
                KeyboardButton(text="📊 Статистика"),
                KeyboardButton(text="📢 Рассылка")
            ],
            [
                KeyboardButton(text="⚙️ Настройки системы"),
                KeyboardButton(text="🔙 Обычный режим")
            ]
        ],
        resize_keyboard=True,
        one_time_keyboard=False
    )
    return keyboard

def get_customer_keyboard():
    """Клавиатура для заказчиков"""
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="➕ Создать задание"),
                KeyboardButton(text="📋 Мои задания")
            ],
            [
                KeyboardButton(text="👥 Нанятые"),
                KeyboardButton(text="📄 Отклики")
            ],
            [
                KeyboardButton(text="💬 Чаты"),
                KeyboardButton(text="📁 Документы")
            ],
            [
                KeyboardButton(text="💬 Поддержка"),
                KeyboardButton(text="👤 Профиль")
            ]
        ],
        resize_keyboard=True,
        one_time_keyboard=False
    )
    return keyboard

def get_profile_keyboard():
    """Клавиатура профиля"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📝 Редактировать профиль", callback_data="edit_profile")
            ],
            [
                InlineKeyboardButton(text="📊 Статистика", callback_data="statistics"),
                InlineKeyboardButton(text="⭐ Рейтинг", callback_data="rating")
            ],
            [
                InlineKeyboardButton(text="🎁 Реферальная программа", callback_data="referral")
            ],
            [
                InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")
            ]
        ]
    )
    return keyboard

def get_edit_profile_keyboard():
    """Клавиатура для редактирования профиля"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="👤 Имя", callback_data="edit_name"),
                InlineKeyboardButton(text="📱 Телефон", callback_data="edit_phone")
            ],
            [
                InlineKeyboardButton(text="🏷️ Добавить роль", callback_data="add_role")
            ],
            [
                InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_profile")
            ]
        ]
    )
    return keyboard

def get_task_keyboard(task_id, user_role='worker'):
    """Клавиатура для задания"""
    if user_role == 'worker':
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="✋ Откликнуться", callback_data=f"respond_{task_id}")
                ],
                [
                    InlineKeyboardButton(text="ℹ️ Подробнее", callback_data=f"details_{task_id}")
                ],
                [
                    InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_tasks")
                ]
            ]
        )
    elif user_role == 'customer':
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="📝 Редактировать", callback_data=f"edit_task_{task_id}")
                ],
                [
                    InlineKeyboardButton(text="👥 Отклики", callback_data=f"task_responses_{task_id}")
                ],
                [
                    InlineKeyboardButton(text="💬 Чат", callback_data=f"task_chat_{task_id}")
                ],
                [
                    InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_my_tasks")
                ]
            ]
        )
    else:  # admin
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="✅ Одобрить", callback_data=f"approve_{task_id}"),
                    InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject_{task_id}")
                ],
                [
                    InlineKeyboardButton(text="📝 Редактировать", callback_data=f"moderate_{task_id}")
                ],
                [
                    InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_moderation")
                ]
            ]
        )
    return keyboard

def get_tasks_navigation(page=0, total_pages=1):
    """Навигация по заданиям"""
    buttons = []
    
    if page > 0:
        buttons.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"tasks_page_{page-1}"))
    
    buttons.append(InlineKeyboardButton(text=f"📄 {page+1}/{total_pages}", callback_data="current_page"))
    
    if page < total_pages - 1:
        buttons.append(InlineKeyboardButton(text="➡️ Вперёд", callback_data=f"tasks_page_{page+1}"))
    
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            buttons,
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="refresh_tasks")],
            [InlineKeyboardButton(text="🔙 Главное меню", callback_data="back_to_main")]
        ]
    )
    return keyboard

def get_settings_keyboard():
    """Клавиатура настроек"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🔔 Уведомления", callback_data="toggle_notifications")
            ],
            [
                InlineKeyboardButton(text="🌍 Регионы поиска", callback_data="set_regions")
            ],
            [
                InlineKeyboardButton(text="💰 Минимальная цена", callback_data="set_min_price")
            ],
            [
                InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")
            ]
        ]
    )
    return keyboard

def get_back_keyboard():
    """Простая клавиатура возврата"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")]
        ]
    )
    return keyboard

def get_calendar_keyboard(year=None, month=None, selected_date=None):
    """Календарь для выбора даты"""
    if year is None:
        year = datetime.now().year
    if month is None:
        month = datetime.now().month
    
    # Название месяца
    month_names = [
        "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
        "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"
    ]
    
    keyboard = []
    
    # Заголовок с месяцем и годом
    keyboard.append([
        InlineKeyboardButton(text="◀️", callback_data=f"cal_prev_{year}_{month}"),
        InlineKeyboardButton(text=f"{month_names[month-1]} {year}", callback_data="ignore"),
        InlineKeyboardButton(text="▶️", callback_data=f"cal_next_{year}_{month}")
    ])
    
    # Дни недели
    keyboard.append([
        InlineKeyboardButton(text="Пн", callback_data="ignore"),
        InlineKeyboardButton(text="Вт", callback_data="ignore"),
        InlineKeyboardButton(text="Ср", callback_data="ignore"),
        InlineKeyboardButton(text="Чт", callback_data="ignore"),
        InlineKeyboardButton(text="Пт", callback_data="ignore"),
        InlineKeyboardButton(text="Сб", callback_data="ignore"),
        InlineKeyboardButton(text="Вс", callback_data="ignore")
    ])
    
    # Календарь
    cal = calendar.monthcalendar(year, month)
    today = datetime.now().date()
    
    for week in cal:
        week_buttons = []
        for day in week:
            if day == 0:
                week_buttons.append(InlineKeyboardButton(text=" ", callback_data="ignore"))
            else:
                date = datetime(year, month, day).date()
                text = str(day)
                
                # Выделяем сегодняшний день
                if date == today:
                    text = f"•{day}•"
                # Выделяем выбранную дату
                elif selected_date and date == selected_date:
                    text = f"[{day}]"
                # Прошедшие дни делаем серыми
                elif date < today:
                    text = f"~{day}~"
                
                callback_data = f"date_{year}_{month}_{day}"
                if date < today:
                    callback_data = "ignore"
                
                week_buttons.append(InlineKeyboardButton(text=text, callback_data=callback_data))
        keyboard.append(week_buttons)
    
    # Кнопки управления
    keyboard.append([
        InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_calendar"),
        InlineKeyboardButton(text="✅ Готово", callback_data="confirm_date")
    ])
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def get_time_keyboard():
    """Клавиатура для выбора времени"""
    keyboard = []
    
    # Генерируем кнопки времени по 2 часа
    times = ["08:00", "10:00", "12:00", "14:00", "16:00", "18:00", "20:00", "22:00"]
    
    row = []
    for i, time in enumerate(times):
        row.append(InlineKeyboardButton(text=time, callback_data=f"time_{time}"))
        if (i + 1) % 2 == 0:  # Каждые 2 кнопки - новая строка
            keyboard.append(row)
            row = []
    
    if row:  # Добавляем оставшиеся кнопки
        keyboard.append(row)
    
    # Кнопки управления
    keyboard.append([
        InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_time"),
        InlineKeyboardButton(text="⏰ Свое время", callback_data="custom_time")
    ])
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def get_hours_keyboard():
    """Клавиатура для выбора количества часов (задание 18)"""
    keyboard = []
    
    # Генерируем кнопки от 4 до 24 часов
    hours = list(range(4, 25))  # 4-24 часа
    
    row = []
    for i, hour in enumerate(hours):
        row.append(InlineKeyboardButton(text=f"{hour}ч", callback_data=f"hours_{hour}"))
        if (i + 1) % 4 == 0:  # По 4 кнопки в ряд
            keyboard.append(row)
            row = []
    
    if row:  # Добавляем оставшиеся кнопки
        keyboard.append(row)
    
    # Кнопки управления
    keyboard.append([
        InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_hours")
    ])
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def get_metro_keyboard():
    """Клавиатура станций метро (добавлена станция Горный институт - задание 19)"""
    metro_stations = [
        "Невский проспект", "Гостиный двор", "Маяковская", "Площадь Восстания",
        "Василеостровская", "Горный институт", "Чёрная речка", "Петроградская",
        "Московская", "Парк Победы", "Электросила", "Фрунзенская",
        "Купчино", "Звёздная", "Московские ворота", "Технологический институт"
    ]
    
    keyboard = []
    row = []
    
    for i, station in enumerate(metro_stations):
        row.append(InlineKeyboardButton(text=station, callback_data=f"metro_{station}"))
        if (i + 1) % 2 == 0:  # По 2 кнопки в ряд
            keyboard.append(row)
            row = []
    
    if row:  # Добавляем оставшиеся кнопки
        keyboard.append(row)
    
    # Кнопки управления
    keyboard.append([
        InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_metro")
    ])
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def get_vacation_keyboard():
    """Клавиатура для управления отпуском"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🏖️ Уйти в отпуск", callback_data="start_vacation")
            ],
            [
                InlineKeyboardButton(text="📅 Мои отпуска", callback_data="my_vacations")
            ],
            [
                InlineKeyboardButton(text="❌ Отменить отпуск", callback_data="cancel_vacation")
            ],
            [
                InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")
            ]
        ]
    )
    return keyboard

def get_reminders_keyboard():
    """Клавиатура для напоминаний"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="➕ Добавить напоминание", callback_data="add_reminder")
            ],
            [
                InlineKeyboardButton(text="📋 Мои напоминания", callback_data="my_reminders")
            ],
            [
                InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")
            ]
        ]
    )
    return keyboard

def get_confirmation_keyboard(action):
    """Клавиатура подтверждения действия"""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Да", callback_data=f"confirm_{action}"),
                InlineKeyboardButton(text="❌ Нет", callback_data=f"cancel_{action}")
            ]
        ]
    )
    return keyboard