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

# Инициализация бота и диспетчера
bot = Bot(token=os.getenv('BOT_TOKEN'))
dp = Dispatcher()
db = Database()

# Глобальные переменные для пагинации
TASKS_PER_PAGE = 3

# Файл блокировки для предотвращения множественного запуска
LOCK_FILE = Path("bot.lock")

# Флаг для graceful shutdown
shutdown_event = asyncio.Event()

def check_bot_running():
    """Проверить, запущен ли уже бот"""
    if LOCK_FILE.exists():
        try:
            with open(LOCK_FILE, 'r') as f:
                pid = int(f.read().strip())
            
            # Проверяем, существует ли процесс
            try:
                os.kill(pid, 0)  # Сигнал 0 не убивает процесс, а только проверяет его существование
                return True
            except OSError:
                # Процесс не существует, удаляем старый lock файл
                LOCK_FILE.unlink()
                return False
        except (ValueError, FileNotFoundError):
            # Некорректный lock файл, удаляем его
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

def signal_handler(signum, frame):
    """Обработчик сигналов для graceful shutdown"""
    logger.info(f"Получен сигнал {signum}, завершение работы...")
    shutdown_event.set()

# Регистрируем обработчики сигналов
signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)
atexit.register(remove_bot_lock)

# Все обработчики команд (копируем из основного файла)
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
    tasks = await db.get_tasks(limit=50)  # Получаем больше для пагинации
    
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
            
            # Форматируем дату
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
            
            # Обрезаем описание если слишком длинное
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

async def manual_polling():
    """Ручной polling с полным контролем ошибок"""
    offset = 0
    timeout = 30
    
    logger.info("🔄 Запуск ручного polling...")
    
    while not shutdown_event.is_set():
        try:
            # Получаем обновления напрямую
            updates = await bot.get_updates(
                offset=offset,
                limit=100,
                timeout=timeout,
                allowed_updates=['message', 'callback_query']
            )
            
            # Обрабатываем обновления
            if updates:
                logger.info(f"📨 Получено {len(updates)} обновлений")
                
                for update in updates:
                    try:
                        # Обрабатываем каждое обновление через диспетчер
                        await dp.feed_update(bot, update)
                        offset = update.update_id + 1
                    except Exception as e:
                        logger.error(f"❌ Ошибка обработки обновления {update.update_id}: {e}")
                        offset = update.update_id + 1  # Пропускаем проблемное обновление
            
        except Exception as e:
            if "Conflict" in str(e):
                logger.error(f"❌ Конфликт polling: {e}")
                logger.info("🧹 Принудительная очистка и повторная попытка...")
                
                try:
                    await bot.delete_webhook(drop_pending_updates=True)
                    await asyncio.sleep(5)
                    
                    # Очищаем старые обновления
                    await bot.get_updates(offset=-1, limit=1, timeout=1)
                    await asyncio.sleep(2)
                    
                    logger.info("✅ API очищен")
                except Exception as clean_e:
                    logger.error(f"❌ Ошибка очистки: {clean_e}")
                
                await asyncio.sleep(10)  # Большая задержка после конфликта
                continue
            else:
                logger.error(f"❌ Ошибка polling: {e}")
                await asyncio.sleep(5)
                continue

async def main():
    """Главная функция запуска бота"""
    # Проверяем, не запущен ли уже бот
    if check_bot_running():
        logger.error("❌ Бот уже запущен! Для остановки существующего экземпляра найдите процесс и завершите его.")
        logger.info("💡 Подсказка: используйте команды:")
        logger.info("   ps aux | grep bot_manual.py")
        logger.info("   kill <PID>")
        sys.exit(1)
    
    # Создаем файл блокировки
    create_bot_lock()
    
    try:
        logger.info("🚀 Запуск бота MoveSPB (ручной режим)...")
        
        # Проверяем токен
        if not os.getenv('BOT_TOKEN'):
            logger.error("❌ BOT_TOKEN не найден в переменных окружения!")
            sys.exit(1)
        
        # Инициализируем базу данных
        logger.info("📊 Инициализация базы данных...")
        await db.init_db()
        
        # Проверяем подключение к Telegram API
        logger.info("🔗 Проверка подключения к Telegram API...")
        try:
            bot_info = await bot.get_me()
            logger.info(f"✅ Бот подключен: @{bot_info.username} (ID: {bot_info.id})")
        except Exception as e:
            logger.error(f"❌ Ошибка подключения к Telegram API: {e}")
            sys.exit(1)
        
        # Принудительная очистка состояния API
        logger.info("🧹 Очистка состояния Telegram API...")
        try:
            # Удаляем webhook если он установлен
            await bot.delete_webhook(drop_pending_updates=True)
            logger.info("✅ Webhook удален, ожидающие обновления сброшены")
            
            # Очищаем старые обновления
            await bot.get_updates(offset=-1, limit=1, timeout=1)
            
            # Даем время API на обработку
            await asyncio.sleep(3)
            
        except Exception as e:
            logger.warning(f"⚠️ Предупреждение при очистке API: {e}")
        
        # Запускаем ручной polling
        await manual_polling()
        
    except KeyboardInterrupt:
        logger.info("⌨️ Получен Ctrl+C, завершение работы...")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
    finally:
        logger.info("🔄 Очистка ресурсов...")
        
        # Закрываем сессию бота
        try:
            await bot.session.close()
            logger.info("✅ Сессия бота закрыта")
        except Exception as e:
            logger.error(f"❌ Ошибка при закрытии сессии: {e}")
        
        # Удаляем файл блокировки
        remove_bot_lock()
        
        logger.info("🏁 Бот остановлен")

if __name__ == '__main__':
    try:
        # Проверяем Python версию
        if sys.version_info < (3, 8):
            logger.error("❌ Требуется Python 3.8 или выше")
            sys.exit(1)
        
        logger.info("🎯 Запуск MoveSPB Telegram Bot (ручной режим)...")
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("⌨️ Программа прервана пользователем")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка при запуске: {e}")
        sys.exit(1)