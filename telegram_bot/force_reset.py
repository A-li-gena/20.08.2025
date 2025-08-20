#!/usr/bin/env python3
"""
Принудительный сброс состояния Telegram Bot API
Решает проблему конфликта getUpdates
"""

import asyncio
import os
import sys
import logging
from aiogram import Bot
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def force_reset_api():
    """Принудительный сброс API состояния"""
    
    token = os.getenv('BOT_TOKEN')
    if not token:
        logger.error("❌ BOT_TOKEN не найден!")
        return False
    
    bot = Bot(token=token)
    
    try:
        logger.info("🔄 Принудительный сброс Telegram API...")
        
        # Подключаемся к боту
        bot_info = await bot.get_me()
        logger.info(f"✅ Подключен: @{bot_info.username}")
        
        # Шаг 1: Многократная очистка webhook
        for i in range(5):
            try:
                logger.info(f"🧹 Очистка webhook #{i+1}...")
                await bot.delete_webhook(drop_pending_updates=True)
                await asyncio.sleep(2)
            except Exception as e:
                logger.info(f"   Попытка {i+1}: {e}")
        
        # Шаг 2: Длительная пауза для освобождения API
        logger.info("⏳ Ожидание освобождения API (30 секунд)...")
        await asyncio.sleep(30)
        
        # Шаг 3: Серия пустых запросов getUpdates для вытеснения другого соединения
        logger.info("🔄 Серия принудительных запросов getUpdates...")
        for i in range(10):
            try:
                logger.info(f"   Запрос #{i+1}...")
                updates = await asyncio.wait_for(
                    bot.get_updates(limit=100, timeout=1), 
                    timeout=3
                )
                logger.info(f"   Получено {len(updates)} обновлений")
                
                # Если получены обновления, подтверждаем их
                if updates:
                    last_id = updates[-1].update_id
                    await bot.get_updates(offset=last_id + 1, limit=1, timeout=1)
                    logger.info(f"   Обновления до ID {last_id} подтверждены")
                
                await asyncio.sleep(3)
            except asyncio.TimeoutError:
                logger.info(f"   Таймаут на запросе #{i+1}")
            except Exception as e:
                if "Conflict" in str(e):
                    logger.info(f"   Конфликт на запросе #{i+1}, продолжаем...")
                else:
                    logger.info(f"   Ошибка на запросе #{i+1}: {e}")
        
        # Шаг 4: Финальная проверка
        logger.info("🔍 Финальная проверка доступности API...")
        try:
            updates = await asyncio.wait_for(
                bot.get_updates(limit=1, timeout=2), 
                timeout=5
            )
            logger.info(f"✅ API свободен! Получено {len(updates)} обновлений")
            return True
        except Exception as e:
            if "Conflict" in str(e):
                logger.error(f"❌ Конфликт все еще есть: {e}")
                return False
            else:
                logger.info(f"⚠️ Другая ошибка (возможно, нормально): {e}")
                return True
        
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
        return False
    finally:
        await bot.session.close()

if __name__ == "__main__":
    logger.info("🎯 Запуск принудительного сброса Telegram API...")
    success = asyncio.run(force_reset_api())
    
    if success:
        print("\n🎉 Сброс завершен успешно!")
        print("💡 Теперь можно запускать бота:")
        print("   python bot.py")
    else:
        print("\n❌ Сброс не удался.")
        print("💡 Возможные причины:")
        print("   1. Бот запущен в другой среде/сервере")
        print("   2. Telegram кэширует соединения (подождите 10-15 минут)")
        print("   3. Нужен webhook режим для продакшена")