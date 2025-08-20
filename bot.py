import asyncio
import logging
import os
from datetime import datetime, timedelta
import json
import re
import aiosqlite

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

from database import Database
from keyboards import (
    get_main_keyboard, get_admin_keyboard, get_customer_keyboard,
    get_profile_keyboard, get_edit_profile_keyboard, get_task_keyboard,
    get_tasks_navigation, get_settings_keyboard, get_back_keyboard,
    get_calendar_keyboard, get_time_keyboard, get_hours_keyboard,
    get_metro_keyboard, get_vacation_keyboard, get_reminders_keyboard,
    get_confirmation_keyboard
)

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Инициализация бота и диспетчера
BOT_TOKEN = "8454762650:AAFYAtVMc2Hv3D5sn4MVvGIxZ_Y4PkwXjMQ"
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)
db = Database()

# Глобальные переменные
TASKS_PER_PAGE = 3
ADMIN_IDS = [123456789]  # ID администраторов

# Состояния для FSM
class UserStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_phone = State()
    waiting_for_custom_time = State()
    waiting_for_reminder_title = State()
    waiting_for_reminder_description = State()
    waiting_for_task_title = State()
    waiting_for_task_description = State()
    waiting_for_task_price = State()
    waiting_for_task_location = State()
    
class ModerationStates(StatesGroup):
    waiting_for_customer_price = State()
    waiting_for_worker_price = State()
    waiting_for_admin_notes = State()

class TaskCreationStates(StatesGroup):
    waiting_for_title = State()
    waiting_for_description = State()
    waiting_for_price = State()
    waiting_for_location = State()
    waiting_for_metro = State()
    waiting_for_date = State()
    waiting_for_time = State()
    waiting_for_hours = State()
    waiting_for_workers_count = State()
    waiting_for_roles = State()
    waiting_for_confirmation = State()

class AdminStates(StatesGroup):
    waiting_for_customer_price = State()
    waiting_for_worker_price = State()
    waiting_for_admin_notes = State()
    waiting_for_broadcast_message = State()

# Временное хранилище данных пользователей
user_data = {}

@dp.message(Command("admin"))
async def cmd_set_admin(message: Message):
    """Команда для установки роли администратора"""
    user_id = message.from_user.id
    await db.set_user_role(user_id, 'admin')
    await message.answer(
        "🔑 <b>Роль изменена!</b>\n\nВы теперь администратор. Перезапустите бота командой /start для обновления меню.",
        parse_mode="HTML"
    )

@dp.message(Command("customer"))
async def cmd_set_customer(message: Message):
    """Команда для установки роли заказчика"""
    user_id = message.from_user.id
    await db.set_user_role(user_id, 'customer')
    await message.answer(
        "👤 <b>Роль изменена!</b>\n\nВы теперь заказчик. Перезапустите бота командой /start для обновления меню.",
        parse_mode="HTML"
    )

@dp.message(Command("help"))
async def cmd_help(message: Message):
    """Команда помощи"""
    help_text = """
🤖 <b>Справка по боту MoveSPB</b>

<b>📋 Основные команды:</b>
• /start - Перезапустить бота
• /help - Показать эту справку
• /admin - Стать администратором
• /customer - Стать заказчиком  
• /worker - Стать исполнителем

<b>🎯 Роли пользователей:</b>
• 👷 <b>Исполнитель</b> - ищет и выполняет задания
• 👤 <b>Заказчик</b> - создает задания для исполнителей
• 🔑 <b>Администратор</b> - модерирует задания и управляет системой

<b>🔥 Основные функции:</b>
• 🔍 Поиск заданий с фильтрами
• 📅 Календарь для выбора дат
• 💰 Sistema ценообразования (разные цены для заказчиков и исполнителей)
• ⭐ Система рейтингов и статуса "проверенный"
• 🏖️ Управление отпусками
• 📅 Напоминания и уведомления
• 💬 Чаты и поддержка

<b>🚇 Доступные станции метро:</b>
Включая новую станцию "Горный институт" и исправленную "Чёрная речка"

<i>По вопросам обращайтесь в поддержку!</i>
    """
    
    await message.answer(help_text, parse_mode="HTML")

@dp.message(Command("status"))
async def cmd_status(message: Message):
    """Показать статус системы"""
    user_id = message.from_user.id
    user = await db.get_user(user_id)
    
    if not user:
        await message.answer("❌ Пользователь не найден")
        return
    
    # Получаем статистику системы
    async with aiosqlite.connect(db.db_path) as db_conn:
        # Общее количество пользователей
        cursor = await db_conn.execute("SELECT COUNT(*) FROM users")
        total_users = (await cursor.fetchone())[0]
        
        # Активные задания
        cursor = await db_conn.execute("SELECT COUNT(*) FROM tasks WHERE status = 'active'")
        active_tasks = (await cursor.fetchone())[0]
        
        # Задания на модерации
        cursor = await db_conn.execute("SELECT COUNT(*) FROM tasks WHERE status = 'pending'")
        pending_tasks = (await cursor.fetchone())[0]
        
        # Проверенные исполнители
        cursor = await db_conn.execute("SELECT COUNT(*) FROM users WHERE is_verified = 1")
        verified_users = (await cursor.fetchone())[0]
    
    status_text = f"""
📊 <b>Статус системы MoveSPB</b>

<b>👥 Пользователи:</b>
• Всего зарегистрировано: {total_users}
• Проверенных исполнителей: {verified_users}

<b>📋 Задания:</b>
• Активных заданий: {active_tasks}
• На модерации: {pending_tasks}

<b>👤 Ваш статус:</b>
• Роль: {user[4].title()}
• Проверенный: {'✅ Да' if user[8] else '❌ Нет'}
• Рейтинг: {user[10]:.1f}/5.0
• Выполнено заданий: {user[9]}

<b>🕐 Система запущена и работает нормально!</b>
    """
    
    await message.answer(status_text, parse_mode="HTML")
async def cmd_set_worker(message: Message):
    """Команда для установки роли работника"""
    user_id = message.from_user.id
    await db.set_user_role(user_id, 'worker')
    await message.answer(
        "👷 <b>Роль изменена!</b>\n\nВы теперь исполнитель. Перезапустите бота командой /start для обновления меню.",
        parse_mode="HTML"
    )
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    user_id = message.from_user.id
    username = message.from_user.username
    first_name = message.from_user.first_name
    
    # Определяем роль пользователя
    role = 'admin' if user_id in ADMIN_IDS else 'worker'
    
    # Добавляем пользователя в БД
    await db.add_user(user_id, username, first_name, role)
    
    welcome_text = f"""
🎉 <b>Добро пожаловать в MoveSPB!</b>

Привет, {first_name}! 👋

Я помогу тебе найти работу грузчика, переезды и другие задания в Санкт-Петербурге.

<b>🔥 Что я умею:</b>
🔍 Показывать актуальные задания
💰 Фильтровать по цене и району  
📱 Отправлять уведомления о новых заказах
📊 Вести статистику твоих откликов
📅 Управлять напоминаниями и отпусками
💬 Обеспечивать связь с поддержкой

<i>Выберите нужный раздел в меню ниже:</i>
    """
    
    # Выбираем клавиатуру в зависимости от роли
    if role == 'admin':
        keyboard = get_admin_keyboard()
    elif role == 'customer':
        keyboard = get_customer_keyboard()
    else:
        keyboard = get_main_keyboard()
    
    await message.answer(
        welcome_text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )

@dp.message(F.text == "🔙 Обычный режим")
async def switch_to_normal_mode(message: Message):
    """Переключение в обычный режим для админов"""
    user_id = message.from_user.id
    user = await db.get_user(user_id)
    
    if not user or user[4] != 'admin':
        await message.answer("❌ Эта функция доступна только администраторам")
        return
    
    await message.answer(
        "👤 <b>Переключение в обычный режим</b>\n\nВы переключились в режим обычного пользователя.",
        reply_markup=get_main_keyboard(),
        parse_mode="HTML"
    )
async def show_tasks(message: Message):
    """Показать список заданий"""
    await send_tasks_page(message, page=0)

async def send_tasks_page(message_or_query, page=0, edit=False):
    """Отправить страницу с заданиями"""
    user_id = message_or_query.from_user.id
    user = await db.get_user(user_id)
    
    if not user:
        text = "❌ Профиль не найден. Попробуйте начать сначала с /start"
        if edit:
            await message_or_query.message.edit_text(text)
        else:
            await message_or_query.answer(text)
        return
    
    # Проверяем, не в отпуске ли пользователь
    if await db.is_user_on_vacation(user_id):
        text = """
🏖️ <b>Вы в отпуске</b>

Вы находитесь в отпуске и не можете видеть новые задания.
        """
        if edit:
            await message_or_query.message.edit_text(text, parse_mode="HTML")
        else:
            await message_or_query.answer(text, parse_mode="HTML")
        return
    
    # Получаем задания
    tasks = await db.get_tasks(limit=50, user_id=user_id)
    
    if not tasks:
        text = """
🔍 <b>Поиск заданий</b>

📭 Сейчас нет доступных заданий.
Попробуйте проверить позже!
        """
        keyboard = get_back_keyboard()
    else:
        # Пагинация
        total_pages = (len(tasks) - 1) // TASKS_PER_PAGE + 1
        start_idx = page * TASKS_PER_PAGE
        end_idx = start_idx + TASKS_PER_PAGE
        page_tasks = tasks[start_idx:end_idx]
        
        text = f"🔍 <b>Поиск заданий</b> (стр. {page+1}/{total_pages})\n\n"
        
        for i, task in enumerate(page_tasks, start_idx + 1):
            task_id, title, description, customer_price, worker_price, location, metro_station, category, created_date, work_date, work_time, hours_count, workers_needed, roles_needed, status, customer_id, verified_only, is_urgent, admin_notes, moderated_by, moderated_at = task
            
            # Проверяем статус "проверенный"
            if verified_only and not user[8]:  # is_verified field
                continue
            
            urgent_text = "🔥 СРОЧНО! " if is_urgent else ""
            verified_text = "✅ Только проверенные" if verified_only else ""
            
            text += f"<b>{i}. {urgent_text}{title}</b>\n"
            text += f"💰 {worker_price:,} ₽ | 📍 {location}\n"
            text += f"🚇 {metro_station} | 👥 {workers_needed} чел.\n"
            text += f"📅 {work_date} в {work_time} ({hours_count}ч)\n"
            if verified_text:
                text += f"{verified_text}\n"
            text += f"/task_{task_id.replace('-', '_')}\n\n"
        
        keyboard = get_tasks_navigation(page, total_pages)
    
    if edit:
        await message_or_query.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    else:
        await message_or_query.answer(text, reply_markup=keyboard, parse_mode="HTML")

@dp.message(F.text.startswith("/task_"))
async def show_task_details(message: Message):
    """Показать детали задания"""
    task_id = message.text[6:].replace('_', '-')  # Убираем /task_ и заменяем _ на -
    user_id = message.from_user.id
    user = await db.get_user(user_id)
    
    task = await db.get_task(task_id)
    if not task:
        await message.answer("❌ Задание не найдено")
        return
    
    task_id, title, description, customer_price, worker_price, location, metro_station, category, created_date, work_date, work_time, hours_count, workers_needed, roles_needed, status, customer_id, verified_only, is_urgent, admin_notes, moderated_by, moderated_at = task
    
    urgent_text = "🔥 СРОЧНО! " if is_urgent else ""
    verified_text = "\n✅ Только для проверенных исполнителей" if verified_only else ""
    
    text = f"""
<b>{urgent_text}{title}</b>

📝 <b>Описание:</b>
{description}

💰 <b>Оплата:</b> {worker_price:,} ₽
📍 <b>Адрес:</b> {location}
🚇 <b>Метро:</b> {metro_station}
📅 <b>Дата:</b> {work_date}
⏰ <b>Время:</b> {work_time}
⏱️ <b>Продолжительность:</b> {hours_count} часов
👥 <b>Требуется:</b> {workers_needed} человек
🏷️ <b>Категория:</b> {category}{verified_text}
    """
    
    keyboard = get_task_keyboard(task_id, user[4] if user else 'worker')  # role field
    
    await message.answer(text, reply_markup=keyboard, parse_mode="HTML")

@dp.message(F.text == "👤 Мой профиль")
async def show_profile(message: Message):
    """Показать профиль пользователя"""
    user_id = message.from_user.id
    user = await db.get_user(user_id)
    
    if user:
        user_id, username, first_name, phone, reg_date, notifications, is_active, role, is_verified, completed_tasks, rating, skip_count, balance, vacation_start, vacation_end, referral_code, referred_by, bonus_points = user
        
        # Получаем статистику
        responses = await db.get_user_responses(user_id)
        
        verified_status = "✅ Проверенный" if is_verified else f"⏳ Не проверенный ({completed_tasks}/10)"
        vacation_status = ""
        if vacation_start and vacation_end:
            vacation_status = f"\n🏖️ Отпуск: {vacation_start} - {vacation_end}"
        
        profile_text = f"""
👤 <b>Мой профиль</b>

<b>👨‍💼 Имя:</b> {first_name or 'Не указано'}
<b>📱 Username:</b> @{username or 'Не указан'}
<b>📞 Телефон:</b> {phone or 'Не указан'}
<b>🏷️ Роль:</b> {role.title()}
<b>📅 Дата регистрации:</b> {reg_date[:10] if reg_date else 'Неизвестно'}

📊 <b>Статистика:</b>
• 📋 Откликов отправлено: {len(responses)}
• ✅ Заданий выполнено: {completed_tasks}
• ⭐ Рейтинг: {rating:.1f}/5.0
• 🎯 Статус: {verified_status}
• 💰 Баланс: {balance:,.0f} ₽
• 🔔 Уведомления: {'✅ Включены' if notifications else '❌ Отключены'}
• 🟢 Статус: {'🟢 Активен' if is_active else '🔴 Неактивен'}{vacation_status}

🎁 <b>Реферальный код:</b> <code>{referral_code}</code>
• 🎁 Бонусные баллы: {bonus_points}
        """
    else:
        profile_text = "❌ Профиль не найден. Попробуйте начать сначала с /start"
    
    await message.answer(
        profile_text,
        reply_markup=get_profile_keyboard(),
        parse_mode="HTML"
    )

@dp.message(F.text == "📋 Мои заказы")
async def show_my_orders(message: Message):
    """Показать заказы пользователя"""
    user_id = message.from_user.id
    responses = await db.get_user_responses(user_id)
    
    if not responses:
        text = """
📋 <b>Мои заказы</b>

📭 У вас пока нет откликов на задания.

Перейдите в раздел "🔍 Поиск заданий" чтобы найти подходящую работу!
        """
    else:
        text = f"📋 <b>Мои заказы</b> ({len(responses)})\n\n"
        
        for i, response in enumerate(responses[:10], 1):  # Показываем последние 10
            response_id, user_id, task_id, response_date, status, on_site, completed, photo_report, customer_rating, worker_rating, title, worker_price, location = response
            
            status_emoji = {
                'pending': '⏳ Ожидание',
                'accepted': '✅ Принят',
                'rejected': '❌ Отклонен',
                'completed': '🎉 Выполнен'
            }.get(status, '❓ Неизвестно')
            
            date_str = response_date[:10] if response_date else 'Неизвестно'
            
            text += f"<b>{i}. {title}</b>\n"
            text += f"💰 {worker_price:,} ₽ | 📍 {location}\n"
            text += f"📊 Статус: {status_emoji}\n"
            text += f"📅 Отклик: {date_str}\n"
            
            if completed and customer_rating:
                text += f"⭐ Оценка: {customer_rating}/5\n"
            
            text += "\n"
    
    await message.answer(
        text,
        reply_markup=get_back_keyboard(),
        parse_mode="HTML"
    )

@dp.message(F.text == "🔔 Уведомления")
async def show_notifications(message: Message):
    """Настройки уведомлений"""
    user_id = message.from_user.id
    user = await db.get_user(user_id)
    
    if user and user[5]:  # notifications field
        status = "🔔 <b>Уведомления включены</b>"
        description = "Вы будете получать уведомления о новых заданиях, подходящих вашим критериям."
    else:
        status = "🔕 <b>Уведомления отключены</b>"
        description = "Включите уведомления, чтобы не пропустить новые задания!"
    
    text = f"""
{status}

{description}

<b>🔔 Типы уведомлений:</b>
• 🆕 Новые задания в вашем районе
• 💰 Задания с высокой оплатой
• ⚡ Срочные задания
• 📞 Ответы заказчиков на ваши отклики
• 📅 Напоминания о предстоящих заданиях
• 🏖️ Уведомления об окончании отпуска
    """
    
    keyboard = get_settings_keyboard()
    
    await message.answer(
        text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )

@dp.message(F.text == "⚙️ Настройки")
async def show_settings(message: Message):
    """Показать настройки"""
    text = """
⚙️ <b>Настройки</b>

Настройте бота под свои предпочтения:

🔔 <b>Уведомления</b> - включить/отключить оповещения
🌍 <b>Регион поиска</b> - выберите районы СПб
💰 <b>Фильтр по цене</b> - минимальная стоимость заданий
📱 <b>Контакты</b> - управление контактной информацией
    """
    
    await message.answer(
        text,
        reply_markup=get_settings_keyboard(),
        parse_mode="HTML"
    )

@dp.message(F.text == "💬 Поддержка")
async def show_support(message: Message):
    """Информация о поддержке (задание 16)"""
    text = """
💬 <b>Поддержка</b>

Если у вас возникли вопросы или проблемы, мы готовы помочь!

<b>📞 Способы связи:</b>
• 📱 Telegram: @support_movespb
• 📧 Email: support@movespb.ru
• 📞 Телефон: +7 (812) 123-45-67

<b>⏰ Время работы поддержки:</b>
Пн-Пт: 9:00 - 18:00
Сб-Вс: 10:00 - 16:00

<b>❓ Частые вопросы:</b>
• Как откликнуться на задание?
• Как получить статус "проверенный"?
• Как работает система оплаты?
• Как оставить отзыв о заказчике?

<i>Мы отвечаем в течение 1-2 часов в рабочее время!</i>
    """
    
    await message.answer(
        text,
        reply_markup=get_back_keyboard(),
        parse_mode="HTML"
    )

@dp.message(F.text == "📅 Напоминания")
async def show_reminders(message: Message):
    """Показать напоминания"""
    user_id = message.from_user.id
    reminders = await db.get_user_reminders(user_id)
    
    text = "📅 <b>Напоминания</b>\n\n"
    
    if not reminders:
        text += "📭 У вас нет активных напоминаний.\n\nДобавьте напоминание, чтобы не забыть о важных делах!"
    else:
        for i, reminder in enumerate(reminders, 1):
            reminder_id, user_id, title, description, reminder_date, is_sent, created_at = reminder
            
            # Парсим дату напоминания
            reminder_dt = datetime.fromisoformat(reminder_date)
            date_str = reminder_dt.strftime("%d.%m.%Y в %H:%M")
            
            text += f"<b>{i}. {title}</b>\n"
            if description:
                text += f"📝 {description}\n"
            text += f"⏰ {date_str}\n\n"
    
    await message.answer(
        text,
        reply_markup=get_reminders_keyboard(),
        parse_mode="HTML"
    )

@dp.message(F.text == "🏖️ Отпуск")
async def show_vacation(message: Message):
    """Показать управление отпуском"""
    user_id = message.from_user.id
    user = await db.get_user(user_id)
    
    if not user:
        await message.answer("❌ Профиль не найден")
        return
    
    vacation_start = user[14]
    vacation_end = user[15]
    
    text = "🏖️ <b>Управление отпуском</b>\n\n"
    
    if vacation_start and vacation_end:
        text += f"📅 Текущий отпуск: {vacation_start} - {vacation_end}\n\n"
        text += "Во время отпуска вам не будут показываться новые задания."
    else:
        text += "Вы сейчас не в отпуске.\n\n"
        text += "Вы можете запланировать отпуск, выбрав даты начала и окончания."
    
    await message.answer(
        text,
        reply_markup=get_vacation_keyboard(),
        parse_mode="HTML"
    )

# Модерация заданий (только для админов)
@dp.message(F.text == "📋 Модерация заданий")
async def show_moderation(message: Message):
    """Показать задания на модерацию (только админы)"""
    user_id = message.from_user.id
    
    if user_id not in ADMIN_IDS:
        await message.answer("❌ У вас нет прав доступа к этой функции")
        return
    
    # Получаем задания со статусом pending
    tasks = await db.get_tasks(limit=20, status='pending')
    
    if not tasks:
        text = """
📋 <b>Модерация заданий</b>

✅ Все задания промодерированы!
Новые задания появятся здесь автоматически.
        """
        keyboard = get_back_keyboard()
    else:
        text = f"📋 <b>Модерация заданий</b> ({len(tasks)} на рассмотрении)\n\n"
        
        for i, task in enumerate(tasks[:5], 1):  # Показываем первые 5
            task_id, title, description, customer_price, worker_price, location, metro_station, category, created_date, work_date, work_time, hours_count, workers_needed, roles_needed, status, customer_id, verified_only, is_urgent, admin_notes, moderated_by, moderated_at = task
            
            text += f"<b>{i}. {title}</b>\n"
            text += f"💰 Цена заказчика: {customer_price:,} ₽\n"
            text += f"📍 {location} | 🚇 {metro_station}\n"
            text += f"📅 {work_date} в {work_time}\n"
            text += f"/moderate_{task_id.replace('-', '_')}\n\n"
        
        keyboard = get_back_keyboard()
    
    await message.answer(text, reply_markup=keyboard, parse_mode="HTML")

# Обработчики для заказчиков
@dp.message(F.text == "➕ Создать задание")
async def create_task_start(message: Message, state: FSMContext):
    """Начало создания задания (для заказчиков)"""
    user_id = message.from_user.id
    user = await db.get_user(user_id)
    
    if not user or user[4] not in ['customer', 'admin']:  # role field
        await message.answer("❌ Эта функция доступна только заказчикам")
        return
    
    await start_task_creation(message, state, db)

@dp.message(F.text == "📢 Рассылка")
async def broadcast_start(message: Message, state: FSMContext):
    """Массовая рассылка (только админы)"""
    await start_broadcast(message, state, ADMIN_IDS)

@dp.message(F.text == "📋 Мои задания")
async def show_my_tasks_customer(message: Message):
    """Показать задания заказчика"""
    user_id = message.from_user.id
    user = await db.get_user(user_id)
    
    if not user or user[4] not in ['customer', 'admin']:
        await message.answer("❌ Эта функция доступна только заказчикам")
        return
    
    # Получаем задания заказчика
    async with aiosqlite.connect(db.db_path) as db_conn:
        cursor = await db_conn.execute("""
            SELECT * FROM tasks WHERE customer_id = ?
            ORDER BY created_date DESC
        """, (user_id,))
        tasks = await cursor.fetchall()
    
    if not tasks:
        text = """
📋 <b>Мои задания</b>

📭 У вас пока нет созданных заданий.

Нажмите "➕ Создать задание" чтобы опубликовать новое задание!
        """
    else:
        text = f"📋 <b>Мои задания</b> ({len(tasks)})\n\n"
        
        for i, task in enumerate(tasks[:10], 1):  # Показываем последние 10
            task_id, title, description, customer_price, worker_price, location, metro_station, category, created_date, work_date, work_time, hours_count, workers_needed, roles_needed, status, customer_id, verified_only, is_urgent, admin_notes, moderated_by, moderated_at = task
            
            status_emoji = {
                'pending': '⏳ На модерации',
                'moderated': '📋 Промодерировано',
                'active': '✅ Активно',
                'rejected': '❌ Отклонено',
                'completed': '🎉 Выполнено'
            }.get(status, '❓ Неизвестно')
            
            date_str = created_date[:10] if created_date else 'Неизвестно'
            
            text += f"<b>{i}. {title}</b>\n"
            text += f"💰 {customer_price:,} ₽ | 📍 {location}\n"
            text += f"📊 Статус: {status_emoji}\n"
            text += f"📅 Создано: {date_str}\n\n"
    
    await message.answer(
        text,
        reply_markup=get_back_keyboard(),
        parse_mode="HTML"
    )

@dp.message(F.text.startswith("/moderate_"))
async def moderate_task_details(message: Message):
    """Показать детали задания для модерации"""
    task_id = message.text[10:].replace('_', '-')  # Убираем /moderate_ и заменяем _ на -
    user_id = message.from_user.id
    
    if user_id not in ADMIN_IDS:
        await message.answer("❌ У вас нет прав доступа к этой функции")
        return
    
    task = await db.get_task(task_id)
    if not task:
        await message.answer("❌ Задание не найдено")
        return
    
    task_id, title, description, customer_price, worker_price, location, metro_station, category, created_date, work_date, work_time, hours_count, workers_needed, roles_needed, status, customer_id, verified_only, is_urgent, admin_notes, moderated_by, moderated_at = task
    
    text = f"""
📋 <b>Модерация задания</b>

<b>📝 {title}</b>

<b>Описание:</b>
{description}

💰 <b>Цена заказчика:</b> {customer_price:,} ₽
💰 <b>Предлагаемая цена рабочему:</b> {worker_price or 'Не указана'} ₽
📍 <b>Адрес:</b> {location}
🚇 <b>Метро:</b> {metro_station}
📅 <b>Дата:</b> {work_date}
⏰ <b>Время:</b> {work_time}
⏱️ <b>Часов:</b> {hours_count}
👥 <b>Требуется:</b> {workers_needed} человек
🏷️ <b>Категория:</b> {category}
✅ <b>Только проверенные:</b> {'Да' if verified_only else 'Нет'}

<b>ID заказчика:</b> {customer_id}
    """
    
    keyboard = get_task_keyboard(task_id, 'admin')
    
    await message.answer(text, reply_markup=keyboard, parse_mode="HTML")

# Callback handlers
# Импорт дополнительных модулей
try:
    from task_creation import (
        TaskCreationStates, start_task_creation, handle_task_title, 
        handle_task_description, handle_task_price, handle_task_location,
        handle_task_date_selection, handle_task_time_selection,
        handle_task_hours_selection, handle_workers_count, handle_role_selection,
        confirm_task_creation, cancel_task_creation
    )
    from admin_handlers import (
        AdminStates, handle_moderate_task, handle_customer_price_input,
        handle_worker_price_input, handle_admin_notes_input, handle_customer_approval,
        handle_quick_approve, handle_quick_reject, start_broadcast,
        handle_broadcast_message, confirm_broadcast, cancel_broadcast
    )
except ImportError as e:
    print(f"Не удалось импортировать дополнительные модули: {e}")
    # Создаем заглушки для состояний
    class TaskCreationStates:
        pass
    class AdminStates:
        pass

@dp.callback_query(F.data.startswith("respond_"))
async def handle_task_response(callback: CallbackQuery):
    """Обработка отклика на задание"""
    task_id = callback.data[8:]  # Убираем "respond_"
    user_id = callback.from_user.id
    
    # Проверяем, не в отпуске ли пользователь
    if await db.is_user_on_vacation(user_id):
        await callback.answer("❌ Вы не можете откликаться на задания, находясь в отпуске!")
        return
    
    # Добавляем отклик
    response_id = await db.add_response(user_id, task_id)
    
    await callback.message.edit_text(
        "✅ <b>Отклик отправлен!</b>\n\nВаш отклик успешно отправлен заказчику. Ожидайте ответа.",
        reply_markup=get_back_keyboard(),
        parse_mode="HTML"
    )
    
    await callback.answer("✅ Отклик отправлен!")

@dp.callback_query(F.data == "add_reminder")
async def add_reminder_start(callback: CallbackQuery, state: FSMContext):
    """Начало добавления напоминания"""
    await callback.message.edit_text(
        "📅 <b>Добавление напоминания</b>\n\nВведите заголовок напоминания:",
        parse_mode="HTML"
    )
    await state.set_state(UserStates.waiting_for_reminder_title)
    await callback.answer()

@dp.message(UserStates.waiting_for_reminder_title)
async def add_reminder_title(message: Message, state: FSMContext):
    """Получение заголовка напоминания"""
    await state.update_data(reminder_title=message.text)
    await message.answer(
        "📝 <b>Описание напоминания</b>\n\nВведите описание напоминания (или отправьте /skip чтобы пропустить):",
        parse_mode="HTML"
    )
    await state.set_state(UserStates.waiting_for_reminder_description)

@dp.message(UserStates.waiting_for_reminder_description)
async def add_reminder_description(message: Message, state: FSMContext):
    """Получение описания напоминания"""
    description = None if message.text == "/skip" else message.text
    await state.update_data(reminder_description=description)
    
    await message.answer(
        "📅 <b>Выберите дату напоминания:</b>",
        reply_markup=get_calendar_keyboard(),
        parse_mode="HTML"
    )

@dp.callback_query(F.data.startswith("date_"))
async def handle_date_selection(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора даты в календаре"""
    date_parts = callback.data.split("_")
    year, month, day = int(date_parts[1]), int(date_parts[2]), int(date_parts[3])
    
    selected_date = datetime(year, month, day).date()
    today = datetime.now().date()
    
    if selected_date < today:
        await callback.answer("❌ Нельзя выбрать прошедшую дату!")
        return
    
    await state.update_data(reminder_date=selected_date)
    
    await callback.message.edit_text(
        f"📅 Выбрана дата: {selected_date.strftime('%d.%m.%Y')}\n\n⏰ <b>Выберите время:</b>",
        reply_markup=get_time_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("time_"))
async def handle_time_selection(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора времени"""
    time_str = callback.data[5:]  # Убираем "time_"
    
    data = await state.get_data()
    reminder_date = data.get('reminder_date')
    reminder_title = data.get('reminder_title')
    reminder_description = data.get('reminder_description')
    
    # Создаем datetime объект
    hour, minute = map(int, time_str.split(':'))
    reminder_datetime = datetime.combine(reminder_date, datetime.min.time().replace(hour=hour, minute=minute))
    
    # Добавляем напоминание в БД
    await db.add_reminder(
        callback.from_user.id, 
        reminder_title, 
        reminder_description,
        reminder_datetime.isoformat()
    )
    
    await callback.message.edit_text(
        f"✅ <b>Напоминание добавлено!</b>\n\n"
        f"📝 <b>{reminder_title}</b>\n"
        f"📅 {reminder_datetime.strftime('%d.%m.%Y в %H:%M')}\n\n"
        f"Мы напомним вам об этом событии!",
        reply_markup=get_back_keyboard(),
        parse_mode="HTML"
    )
    
    await state.clear()
    await callback.answer("✅ Напоминание добавлено!")

@dp.callback_query(F.data.startswith("cal_"))
async def handle_calendar_navigation(callback: CallbackQuery):
    """Навигация по календарю"""
    action = callback.data.split("_")[1]  # prev или next
    year = int(callback.data.split("_")[2])
    month = int(callback.data.split("_")[3])
    
    if action == "prev":
        month -= 1
        if month == 0:
            month = 12
            year -= 1
    else:  # next
        month += 1
        if month == 13:
            month = 1
            year += 1
    
    # Не позволяем переходить в прошлые месяцы
    current_date = datetime.now()
    if year < current_date.year or (year == current_date.year and month < current_date.month):
        await callback.answer("❌ Нельзя выбрать прошедший месяц!")
        return
    
    await callback.message.edit_reply_markup(
        reply_markup=get_calendar_keyboard(year, month)
    )
    await callback.answer()

@dp.callback_query(F.data == "start_vacation")
async def start_vacation(callback: CallbackQuery):
    """Начало оформления отпуска"""
    await callback.message.edit_text(
        "🏖️ <b>Оформление отпуска</b>\n\n📅 Выберите дату начала отпуска:",
        reply_markup=get_calendar_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@dp.callback_query(F.data == "toggle_notifications")
async def toggle_notifications(callback: CallbackQuery):
    """Переключение уведомлений"""
    user_id = callback.from_user.id
    user = await db.get_user(user_id)
    
    if user:
        new_status = not user[5]  # Инвертируем текущий статус
        await db.update_user_notifications(user_id, new_status)
        
        status_text = "включены" if new_status else "отключены"
        await callback.message.edit_text(
            f"🔔 Уведомления {status_text}!",
            reply_markup=get_back_keyboard()
        )
    
    await callback.answer()

@dp.callback_query(F.data.startswith("back_"))
async def handle_back_buttons(callback: CallbackQuery):
    """Обработка кнопок возврата"""
    action = callback.data[5:]  # Убираем "back_"
    
    if action == "to_main":
        await callback.message.delete()
        await cmd_start(callback.message)
    elif action == "to_tasks":
        await send_tasks_page(callback, page=0, edit=True)
    elif action == "to_profile":
        await callback.message.delete()
        # Re-send profile message
        message = callback.message
        message.from_user = callback.from_user
        await show_profile(message)
    
    await callback.answer()

@dp.callback_query(F.data == "ignore")
async def ignore_callback(callback: CallbackQuery):
    """Игнорировать callback (для декоративных кнопок)"""
    await callback.answer()

# FSM обработчики для создания заданий
@dp.message(TaskCreationStates.waiting_for_title)
async def task_title_handler(message: Message, state: FSMContext):
    """Обработчик названия задания"""
    await handle_task_title(message, state)

@dp.message(TaskCreationStates.waiting_for_description)
async def task_description_handler(message: Message, state: FSMContext):
    """Обработчик описания задания"""
    await handle_task_description(message, state)

@dp.message(TaskCreationStates.waiting_for_price)
async def task_price_handler(message: Message, state: FSMContext):
    """Обработчик цены задания"""
    await handle_task_price(message, state)

@dp.message(TaskCreationStates.waiting_for_location)
async def task_location_handler(message: Message, state: FSMContext):
    """Обработчик адреса задания"""
    await handle_task_location(message, state)

@dp.message(TaskCreationStates.waiting_for_workers_count)
async def task_workers_handler(message: Message, state: FSMContext):
    """Обработчик количества работников"""
    await handle_workers_count(message, state)

# Callback обработчики для создания заданий
@dp.callback_query(F.data.startswith("metro_"))
async def task_metro_callback(callback: CallbackQuery, state: FSMContext):
    """Обработчик выбора метро для задания"""
    metro_station = callback.data[6:]  # Убираем "metro_"
    await state.update_data(metro_station=metro_station)
    
    await callback.message.edit_text(
        f"🚇 Выбрано метро: {metro_station}\n\n📅 <b>Выберите дату выполнения:</b>",
        reply_markup=get_calendar_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(TaskCreationStates.waiting_for_date)
    await callback.answer()

@dp.callback_query(F.data.startswith("date_"), TaskCreationStates.waiting_for_date)
async def task_date_callback(callback: CallbackQuery, state: FSMContext):
    """Обработчик выбора даты для задания"""
    await handle_task_date_selection(callback, state)

@dp.callback_query(F.data.startswith("time_"), TaskCreationStates.waiting_for_time)
async def task_time_callback(callback: CallbackQuery, state: FSMContext):
    """Обработчик выбора времени для задания"""
    await handle_task_time_selection(callback, state)

@dp.callback_query(F.data.startswith("hours_"), TaskCreationStates.waiting_for_hours)
async def task_hours_callback(callback: CallbackQuery, state: FSMContext):
    """Обработчик выбора часов для задания"""
    await handle_task_hours_selection(callback, state)

@dp.callback_query(F.data.startswith("role_"))
async def task_role_callback(callback: CallbackQuery, state: FSMContext):
    """Обработчик выбора ролей для задания"""
    await handle_role_selection(callback, state)

@dp.callback_query(F.data == "roles_done")
async def task_roles_done_callback(callback: CallbackQuery, state: FSMContext):
    """Завершение выбора ролей"""
    await handle_role_selection(callback, state)

@dp.callback_query(F.data == "confirm_task_creation")
async def confirm_task_callback(callback: CallbackQuery, state: FSMContext):
    """Подтверждение создания задания"""
    await confirm_task_creation(callback, state, db)

@dp.callback_query(F.data == "cancel_task_creation")
async def cancel_task_callback(callback: CallbackQuery, state: FSMContext):
    """Отмена создания задания"""
    await cancel_task_creation(callback, state)

# FSM обработчики для модерации
@dp.message(AdminStates.waiting_for_customer_price)
async def admin_customer_price_handler(message: Message, state: FSMContext):
    """Обработчик цены для заказчика при модерации"""
    await handle_customer_price_input(message, state)

@dp.message(AdminStates.waiting_for_worker_price)
async def admin_worker_price_handler(message: Message, state: FSMContext):
    """Обработчик цены для исполнителя при модерации"""
    await handle_worker_price_input(message, state)

@dp.message(AdminStates.waiting_for_admin_notes)
async def admin_notes_handler(message: Message, state: FSMContext):
    """Обработчик заметок администратора"""
    await handle_admin_notes_input(message, state, db, bot)

@dp.message(AdminStates.waiting_for_broadcast_message)
async def broadcast_message_handler(message: Message, state: FSMContext):
    """Обработчик сообщения для рассылки"""
    await handle_broadcast_message(message, state, db, bot)

# Callback обработчики для модерации
@dp.callback_query(F.data.startswith("moderate_"))
async def moderate_task_callback(callback: CallbackQuery, state: FSMContext):
    """Callback для модерации задания"""
    await handle_moderate_task(callback, state, db, ADMIN_IDS)

@dp.callback_query(F.data.startswith("approve_moderated_"))
async def approve_moderated_callback(callback: CallbackQuery):
    """Одобрение промодерированного задания заказчиком"""
    await handle_customer_approval(callback, db)

@dp.callback_query(F.data.startswith("reject_moderated_"))
async def reject_moderated_callback(callback: CallbackQuery):
    """Отклонение промодерированного задания заказчиком"""
    await handle_customer_approval(callback, db)

@dp.callback_query(F.data.startswith("approve_"))
async def quick_approve_callback(callback: CallbackQuery):
    """Быстрое одобрение задания админом"""
    await handle_quick_approve(callback, db, bot, ADMIN_IDS)

@dp.callback_query(F.data.startswith("reject_"))
async def quick_reject_callback(callback: CallbackQuery):
    """Быстрое отклонение задания админом"""
    await handle_quick_reject(callback, db, bot, ADMIN_IDS)

@dp.callback_query(F.data == "confirm_broadcast")
async def confirm_broadcast_callback(callback: CallbackQuery, state: FSMContext):
    """Подтверждение рассылки"""
    await confirm_broadcast(callback, state, db, bot)

@dp.callback_query(F.data == "cancel_broadcast")
async def cancel_broadcast_callback(callback: CallbackQuery, state: FSMContext):
    """Отмена рассылки"""
    await cancel_broadcast(callback, state)

async def main():
    """Главная функция запуска бота"""
    # Инициализируем базу данных
    await db.init_db()
    
    # Запускаем бота
    logger.info("Бот запущен!")
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())