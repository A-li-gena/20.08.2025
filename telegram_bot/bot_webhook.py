#!/usr/bin/env python3
"""
Telegram бот MoveSPB с использованием webhook (решение проблемы конфликта)
"""

import asyncio
import logging
import os
import signal
import sys
import atexit
from datetime import datetime
from pathlib import Path

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
from dotenv import load_dotenv

from database import Database
from keyboards import (
    get_main_keyboard, get_profile_keyboard, get_task_keyboard,
    get_tasks_navigation, get_settings_keyboard, get_back_keyboard
)

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Конфигурация webhook
WEBHOOK_HOST = "0.0.0.0" 
WEBHOOK_PORT = 8080
WEBHOOK_PATH = "/webhook"
WEBHOOK_URL = f"http://localhost:{WEBHOOK_PORT}{WEBHOOK_PATH}"

# Инициализация бота и диспетчера
bot = Bot(token=os.getenv('BOT_TOKEN'))
dp = Dispatcher()
db = Database()

# Глобальные переменные для пагинации
TASKS_PER_PAGE = 3

# Файл блокировки для предотвращения множественного запуска
LOCK_FILE = Path("bot_webhook.lock")

def check_bot_running():
    """Проверить, запущен ли уже бот"""
    if LOCK_FILE.exists():
        try:
            with open(LOCK_FILE, 'r') as f:
                pid = int(f.read().strip())
            
            try:
                os.kill(pid, 0)
                return True
            except OSError:
                LOCK_FILE.unlink()
                return False
        except (ValueError, FileNotFoundError):
            LOCK_FILE.unlink()
            return False
    return False

def create_bot_lock():
    """Создать файл блокировки"""
    with open(LOCK_FILE, 'w') as f:
        f.write(str(os.getpid()))
    logger.info(f"Создан lock файл: {LOCK_FILE} (PID: {os.getpid()})")

def remove_bot_lock():
    """Удалить файл блокировки"""
    try:
        if LOCK_FILE.exists():
            LOCK_FILE.unlink()
            logger.info(f"Lock файл удален: {LOCK_FILE}")
    except Exception as e:
        logger.error(f"Ошибка при удалении lock файла: {e}")

atexit.register(remove_bot_lock)

# Обработчики команд
@dp.message(Command("start"))
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    user_id = message.from_user.id
    username = message.from_user.username
    first_name = message.from_user.first_name
    
    # Добавляем пользователя в БД
    await db.add_user(user_id, username, first_name)
    
    welcome_text = f"""
🎉 <b>Добро пожаловать в MoveSPB!</b>

Привет, {first_name}! 👋

Я помогу тебе найти работу грузчика, переезды и другие задания в Санкт-Петербурге.

<b>🔥 Что я умею:</b>
🔍 Показывать актуальные задания
💰 Фильтровать по цене и району
📱 Отправлять уведомления о новых заказах
📊 Вести статистику твоих откликов

<i>Выберите нужный раздел в меню ниже:</i>
    """
    
    await message.answer(
        welcome_text,
        reply_markup=get_main_keyboard(),
        parse_mode="HTML"
    )

@dp.message(F.text == "🔍 Поиск заданий")
async def show_tasks(message: Message):
    """Показать список заданий"""
    await send_tasks_page(message, page=0)

async def send_tasks_page(message_or_query, page=0, edit=False):
    """Отправить страницу с заданиями"""
    tasks = await db.get_tasks(limit=50)
    
    if not tasks:
        text = "📭 <b>Заданий пока нет</b>\n\nПопробуйте обновить список позже."
        keyboard = get_back_keyboard()
    else:
        # Пагинация
        start_idx = page * TASKS_PER_PAGE
        end_idx = start_idx + TASKS_PER_PAGE
        page_tasks = tasks[start_idx:end_idx]
        total_pages = (len(tasks) + TASKS_PER_PAGE - 1) // TASKS_PER_PAGE
        
        text = f"🔍 <b>Доступные задания</b> (стр. {page + 1}/{total_pages})\n\n"
        
        for i, task in enumerate(page_tasks, 1):
            task_id, title, description, price, location, category, created_date, is_active = task
            
            try:
                created = datetime.fromisoformat(created_date.replace('Z', '+00:00'))
                date_str = created.strftime("%d.%m в %H:%M")
            except:
                date_str = "Сегодня"
            
            text += f"<b>{start_idx + i}. {title}</b>\n"
            text += f"💰 <b>{price:,} ₽</b>\n"
            text += f"📍 {location}\n"
            text += f"🏷️ {category}\n"
            text += f"🗓️ {date_str}\n\n"
            
            desc = description[:100] + "..." if len(description) > 100 else description
            text += f"<i>{desc}</i>\n\n"
            text += f"👆 Нажмите /task_{task_id} для подробностей\n\n"
            text += "─" * 30 + "\n\n"
        
        keyboard = get_tasks_navigation(page, total_pages)

    if edit and hasattr(message_or_query, 'edit_text'):
        try:
            await message_or_query.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
        except:
            await message_or_query.answer(text, reply_markup=keyboard, parse_mode="HTML")
    else:
        await message_or_query.answer(text, reply_markup=keyboard, parse_mode="HTML")

@dp.callback_query(F.data.startswith("tasks_page_"))
async def navigate_tasks(callback_query: CallbackQuery):
    """Навигация по страницам задач"""
    page = int(callback_query.data.split("_")[-1])
    await send_tasks_page(callback_query, page, edit=True)

@dp.callback_query(F.data == "back_to_main")
async def back_to_main(callback_query: CallbackQuery):
    """Вернуться в главное меню"""
    await callback_query.message.delete()
    await callback_query.message.answer(
        "🏠 <b>Главное меню</b>\n\nВыберите нужный раздел:",
        reply_markup=get_main_keyboard(),
        parse_mode="HTML"
    )

async def main():
    """Главная функция запуска бота"""
    
    # Проверяем, не запущен ли уже бот
    if check_bot_running():
        logger.error("❌ Webhook бот уже запущен!")
        sys.exit(1)
    
    # Создаем файл блокировки
    create_bot_lock()
    
    try:
        logger.info("🚀 Запуск бота MoveSPB (webhook режим)...")
        
        # Проверяем токен
        if not os.getenv('BOT_TOKEN'):
            logger.error("❌ BOT_TOKEN не найден!")
            sys.exit(1)
        
        # Инициализируем базу данных
        logger.info("📊 Инициализация базы данных...")
        await db.init_db()
        
        # Проверяем подключение к API
        logger.info("🔗 Проверка подключения к Telegram API...")
        try:
            bot_info = await bot.get_me()
            logger.info(f"✅ Бот подключен: @{bot_info.username} (ID: {bot_info.id})")
        except Exception as e:
            logger.error(f"❌ Ошибка подключения: {e}")
            sys.exit(1)
        
        # Настраиваем webhook
        logger.info("🔗 Настройка webhook...")
        try:
            # Удаляем предыдущий webhook
            await bot.delete_webhook(drop_pending_updates=True)
            await asyncio.sleep(1)
            
            # Устанавливаем новый webhook (для локального тестирования используем фиктивный URL)
            # В продакшене здесь должен быть реальный внешний URL
            webhook_url = "https://example.com/webhook"  # Фиктивный URL для тестирования
            await bot.set_webhook(webhook_url, allowed_updates=['message', 'callback_query'])
            logger.info(f"✅ Webhook установлен: {webhook_url}")
            
        except Exception as e:
            logger.error(f"❌ Ошибка настройки webhook: {e}")
            # Переключаемся обратно на polling если webhook не работает
            logger.info("🔄 Переключение на локальный polling...")
            await run_local_polling()
            return
        
        # Создаем веб-приложение
        logger.info("🌐 Запуск веб-сервера...")
        app = web.Application()
        
        # Настраиваем обработчик webhook
        SimpleRequestHandler(
            dispatcher=dp,
            bot=bot,
        ).register(app, path=WEBHOOK_PATH)
        
        setup_application(app, dp, bot=bot)
        
        # Запускаем сервер
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, WEBHOOK_HOST, WEBHOOK_PORT)
        await site.start()
        
        logger.info(f"✅ Webhook сервер запущен на {WEBHOOK_HOST}:{WEBHOOK_PORT}")
        logger.info("🔄 Бот работает в webhook режиме...")
        
        # Ждем завершения
        try:
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            logger.info("⌨️ Получен Ctrl+C, завершение работы...")
        
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
    finally:
        logger.info("🔄 Очистка ресурсов...")
        
        try:
            await bot.delete_webhook()
            await bot.session.close()
            logger.info("✅ Webhook удален, сессия закрыта")
        except Exception as e:
            logger.error(f"❌ Ошибка при очистке: {e}")
        
        remove_bot_lock()
        logger.info("🏁 Бот остановлен")

async def run_local_polling():
    """Fallback: локальный polling без конфликтов"""
    logger.info("🔄 Запуск локального polling (fallback)...")
    
    # Дополнительная очистка
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await asyncio.sleep(5)  # Ждем дольше
        
        # Пытаемся очистить все обновления
        updates = await bot.get_updates(offset=-1, limit=1, timeout=1)
        if updates:
            logger.info(f"Очищено {len(updates)} старых обновлений")
        
        await asyncio.sleep(3)
        
        # Запускаем простой polling
        logger.info("✅ Запуск simple polling...")
        await dp.start_polling(bot, allowed_updates=['message', 'callback_query'])
        
    except Exception as e:
        logger.error(f"❌ Ошибка fallback polling: {e}")

if __name__ == '__main__':
    try:
        if sys.version_info < (3, 8):
            logger.error("❌ Требуется Python 3.8 или выше")
            sys.exit(1)
        
        logger.info("🎯 Запуск MoveSPB Telegram Bot (webhook)...")
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("⌨️ Программа прервана пользователем")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка при запуске: {e}")
        sys.exit(1)