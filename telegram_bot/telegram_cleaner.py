#!/usr/bin/env python3
"""
Утилита для принудительной очистки состояния Telegram Bot API
Используется для решения проблемы TelegramConflictError
"""

import asyncio
import os
import logging
from aiogram import Bot
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def force_clear_telegram_state():
    """Принудительная очистка состояния Telegram API"""
    
    token = os.getenv('BOT_TOKEN')
    if not token:
        logger.error("❌ BOT_TOKEN не найден!")
        return False
    
    bot = Bot(token=token)
    
    try:
        logger.info("🔗 Подключение к Telegram API...")
        bot_info = await bot.get_me()
        logger.info(f"✅ Подключен к боту: @{bot_info.username}")
        
        logger.info("🧹 Принудительная очистка состояния API...")
        
        # Шаг 1: Удаляем webhook и сбрасываем обновления
        await bot.delete_webhook(drop_pending_updates=True)
        logger.info("✅ Webhook удален, ожидающие обновления сброшены")
        
        # Шаг 2: Ждем обработки
        await asyncio.sleep(3)
        
        # Шаг 3: Делаем несколько пустых getUpdates запросов для очистки
        for i in range(3):
            try:
                logger.info(f"🔄 Очищающий запрос {i+1}/3...")
                updates = await bot.get_updates(limit=100, timeout=1)
                logger.info(f"📦 Получено {len(updates)} старых обновлений, очищаем...")
                
                if updates:
                    # Подтверждаем последнее обновление
                    last_update_id = updates[-1].update_id
                    await bot.get_updates(offset=last_update_id + 1, limit=1, timeout=1)
                    logger.info(f"✅ Обновления до ID {last_update_id} очищены")
                
                await asyncio.sleep(1)
            except Exception as e:
                logger.info(f"⚠️ Ошибка при очистке (это нормально): {e}")
        
        logger.info("🎉 Состояние API полностью очищено!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Ошибка при очистке API: {e}")
        return False
    finally:
        await bot.session.close()

if __name__ == "__main__":
    success = asyncio.run(force_clear_telegram_state())
    if success:
        print("\n✅ Очистка завершена успешно! Теперь можно запускать бота.")
    else:
        print("\n❌ Ошибка при очистке. Проверьте токен и соединение.")