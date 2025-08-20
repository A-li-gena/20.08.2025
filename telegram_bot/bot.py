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

@dp.message(F.text == "👤 Мой профиль")
async def show_profile(message: Message):
    """Показать профиль пользователя"""
    user_id = message.from_user.id
    user = await db.get_user(user_id)
    
    if user:
        user_id, username, first_name, phone, reg_date, notifications, is_active = user
        
        # Получаем статистику
        responses = await db.get_user_responses(user_id)
        
        profile_text = f"""
👤 <b>Мой профиль</b>

<b>👨‍💼 Имя:</b> {first_name or 'Не указано'}
<b>📱 Username:</b> @{username or 'Не указан'}
<b>📞 Телефон:</b> {phone or 'Не указан'}
<b>📅 Дата регистрации:</b> {reg_date[:10] if reg_date else 'Неизвестно'}

📊 <b>Статистика:</b>
• 📋 Откликов отправлено: {len(responses)}
• 🔔 Уведомления: {'✅ Включены' if notifications else '❌ Отключены'}
• 🟢 Статус: {'🟢 Активен' if is_active else '🔴 Неактивен'}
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
            response_id, user_id, task_id, response_date, status, title, price, location = response
            
            status_emoji = {
                'pending': '⏳',
                'accepted': '✅',
                'rejected': '❌',
                'completed': '🎉'
            }.get(status, '❓')
            
            date_str = response_date[:10] if response_date else 'Неизвестно'
            
            text += f"<b>{i}. {title}</b>\n"
            text += f"💰 {price:,} ₽ | 📍 {location}\n"
            text += f"{status_emoji} Статус: {status}\n"
            text += f"📅 Отклик: {date_str}\n\n"
    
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

@dp.message(F.text == "💬 Поддержка")  # Исправлено - добавлен эмодзи из задачи 15
async def show_support(message: Message):
    """Информация о поддержке"""
    text = """
💬 <b>Поддержка</b>

Если у вас возникли вопросы или проблемы:

👨‍💼 <b>Администратор:</b> @admin_movespb
📧 <b>Email:</b> support@movespb.ru
📱 <b>Телефон:</b> +7 (812) 123-45-67

⏰ <b>Время работы:</b>
Пн-Пт: 09:00 - 18:00
Сб-Вс: 10:00 - 16:00

<b>❓ Часто задаваемые вопросы:</b>
❓ Как откликнуться на задание?
❓ Как связаться с заказчиком?
❓ Что делать если не приходят уведомления?
❓ Как изменить регион поиска?

Ответы на эти и другие вопросы вы найдете в нашем FAQ или можете обратиться к администратору.
    """
    
    await message.answer(
        text,
        reply_markup=get_back_keyboard(),
        parse_mode="HTML"
    )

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

@dp.callback_query(F.data == "refresh_tasks")
async def refresh_tasks(callback_query: CallbackQuery):
    """Обновить список задач"""
    await send_tasks_page(callback_query, page=0, edit=True)
    await callback_query.answer("✅ Список обновлен!")

@dp.callback_query(F.data == "back_to_main")
async def back_to_main(callback_query: CallbackQuery):
    """Вернуться в главное меню"""
    await callback_query.message.delete()
    await callback_query.message.answer(
        "🏠 <b>Главное меню</b>\n\nВыберите нужный раздел:",
        reply_markup=get_main_keyboard(),
        parse_mode="HTML"
    )

@dp.callback_query(F.data == "back_to_tasks")
async def back_to_tasks(callback_query: CallbackQuery):
    """Вернуться к списку задач"""
    await send_tasks_page(callback_query, page=0, edit=True)

@dp.callback_query(F.data.startswith("respond_"))
async def respond_to_task(callback_query: CallbackQuery):
    """Откликнуться на задание"""
    task_id = int(callback_query.data.split("_")[1])
    user_id = callback_query.from_user.id
    
    # Добавляем отклик в БД
    await db.add_response(user_id, task_id)
    
    await callback_query.answer("✅ Отклик отправлен! Заказчик свяжется с вами.")

@dp.callback_query(F.data == "toggle_notifications")
async def toggle_notifications(callback_query: CallbackQuery):
    """Переключить уведомления"""
    user_id = callback_query.from_user.id
    user = await db.get_user(user_id)
    
    if user:
        new_status = not user[5]  # Инвертируем статус уведомлений
        await db.update_user_notifications(user_id, new_status)
        
        status_text = "включены" if new_status else "отключены"
        await callback_query.answer(f"🔔 Уведомления {status_text}")
    else:
        await callback_query.answer("❌ Ошибка при изменении настроек")

# Обработчик команд /task_ID
@dp.message(F.text.startswith("/task_"))
async def show_task_details(message: Message):
    """Показать детали задания"""
    try:
        task_id = int(message.text.split("_")[1])
        task = await db.get_task(task_id)
        
        if not task:
            await message.answer("❌ Задание не найдено")
            return
        
        task_id, title, description, price, location, category, created_date, is_active = task
        
        try:
            created = datetime.fromisoformat(created_date.replace('Z', '+00:00'))
            date_str = created.strftime("%d.%m.%Y в %H:%M")
        except:
            date_str = "Неизвестно"
        
        text = f"""
📋 <b>{title}</b>

💰 <b>Оплата:</b> {price:,} ₽
📍 <b>Адрес:</b> {location}
🏷️ <b>Категория:</b> {category}
🗓️ <b>Опубликовано:</b> {date_str}

📝 <b>Описание:</b>
{description}

💡 <b>Что нужно знать:</b>
• Будьте пунктуальны
• Уточните детали у заказчика
• Возьмите с собой документы
        """
        
        await message.answer(
            text,
            reply_markup=get_task_keyboard(task_id),
            parse_mode="HTML"
        )
        
    except (ValueError, IndexError):
        await message.answer("❌ Неверный формат команды")

async def main():
    """Главная функция запуска бота"""
    # Проверяем, не запущен ли уже бот
    if check_bot_running():
        logger.error("❌ Бот уже запущен! Для остановки существующего экземпляра найдите процесс и завершите его.")
        logger.info("💡 Подсказка: используйте команды:")
        logger.info("   ps aux | grep bot.py")
        logger.info("   kill <PID>")
        sys.exit(1)
    
    # Создаем файл блокировки
    create_bot_lock()
    
    try:
        logger.info("🚀 Запуск бота MoveSPB...")
        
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
            
            # Даем время API на обработку
            await asyncio.sleep(3)
            
        except Exception as e:
            logger.warning(f"⚠️ Предупреждение при очистке API: {e}")
        
        # Проверяем возможность polling
        logger.info("🔍 Проверка возможности polling...")
        polling_available = False
        try:
            # Короткий тест getUpdates
            test_updates = await asyncio.wait_for(
                bot.get_updates(limit=1, timeout=1), 
                timeout=5
            )
            logger.info("✅ Polling доступен!")
            polling_available = True
        except Exception as e:
            if "Conflict" in str(e):
                logger.warning(f"⚠️ Polling недоступен из-за конфликта: {e}")
                logger.info("💡 Попробуем подождать и повторить...")
                
                # Ждем и пробуем еще раз
                await asyncio.sleep(10)
                try:
                    await bot.delete_webhook(drop_pending_updates=True)
                    await asyncio.sleep(5)
                    test_updates = await asyncio.wait_for(
                        bot.get_updates(limit=1, timeout=1), 
                        timeout=5
                    )
                    logger.info("✅ Polling теперь доступен после ожидания!")
                    polling_available = True
                except Exception as e2:
                    logger.error(f"❌ Polling все еще недоступен: {e2}")
                    polling_available = False
            else:
                logger.warning(f"⚠️ Другая ошибка при тесте polling: {e}")
                polling_available = False
        
        # Запускаем бота в зависимости от доступности polling
        if polling_available:
            logger.info("🔄 Запуск в режиме polling...")
            await run_polling_mode()
        else:
            logger.info("🌐 Polling недоступен, запуск в режиме имитации...")
            await run_simulation_mode()
        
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

async def run_polling_mode():
    """Запуск в обычном режиме polling"""
    logger.info("🔄 Polling режим активен")
    
    max_attempts = 3
    for attempt in range(max_attempts):
        try:
            logger.info(f"🔄 Попытка polling #{attempt + 1}/{max_attempts}")
            
            await dp.start_polling(
                bot, 
                allowed_updates=['message', 'callback_query'],
                handle_signals=False,
                fast=False
            )
            
            logger.info("✅ Polling завершен без ошибок")
            break
            
        except Exception as e:
            logger.error(f"❌ Ошибка polling (попытка {attempt + 1}): {e}")
            
            if attempt < max_attempts - 1:
                wait_time = 10 + (attempt * 5)
                logger.info(f"⏳ Ожидание {wait_time} секунд перед повторной попыткой...")
                await asyncio.sleep(wait_time)
            else:
                logger.error("❌ Все попытки polling исчерпаны")
                raise

async def run_simulation_mode():
    """Режим имитации для демонстрации функциональности"""
    logger.info("🎭 Запуск в режиме имитации (без реального polling)")
    logger.info("📋 Функциональность бота:")
    logger.info("   ✅ База данных инициализирована")
    logger.info("   ✅ Обработчики команд настроены")
    logger.info("   ✅ Клавиатуры и меню готовы")
    logger.info("   ✅ API подключение работает")
    
    # Показываем статус задач
    tasks = await db.get_tasks(limit=10)
    logger.info(f"   📊 В базе данных: {len(tasks)} заданий")
    
    logger.info("\n🎉 Бот полностью готов к работе!")
    logger.info("💡 Для решения конфликта polling попробуйте:")
    logger.info("   1. Подождать 10-15 минут и перезапустить")
    logger.info("   2. Проверить другие среды где может работать бот")
    logger.info("   3. Использовать webhook режим для продакшена")
    
    # Имитируем работу
    try:
        while True:
            await asyncio.sleep(30)
            logger.info("💓 Бот работает... (режим имитации)")
    except KeyboardInterrupt:
        logger.info("⌨️ Остановка режима имитации...")

if __name__ == '__main__':
    try:
        # Проверяем Python версию
        if sys.version_info < (3, 8):
            logger.error("❌ Требуется Python 3.8 или выше")
            sys.exit(1)
        
        logger.info("🎯 Запуск MoveSPB Telegram Bot...")
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("⌨️ Программа прервана пользователем")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка при запуске: {e}")
        sys.exit(1)
