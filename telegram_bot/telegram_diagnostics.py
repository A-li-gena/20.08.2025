#!/usr/bin/env python3
"""
Диагностика состояния Telegram Bot API
Проверяет webhook, активные соединения и другие параметры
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

async def diagnose_telegram_bot():
    """Полная диагностика состояния бота"""
    
    token = os.getenv('BOT_TOKEN')
    if not token:
        logger.error("❌ BOT_TOKEN не найден!")
        return False
    
    bot = Bot(token=token)
    
    try:
        logger.info("🔍 Диагностика Telegram Bot API...")
        logger.info(f"📱 Токен: {token[:10]}...{token[-10:]}")
        
        # Шаг 1: Получаем информацию о боте
        logger.info("\n1️⃣ Проверка информации о боте:")
        try:
            bot_info = await bot.get_me()
            logger.info(f"✅ Бот найден: @{bot_info.username} (ID: {bot_info.id})")
            logger.info(f"   Имя: {bot_info.first_name}")
            logger.info(f"   Может читать все сообщения: {bot_info.can_read_all_group_messages}")
            logger.info(f"   Поддерживает inline: {bot_info.supports_inline_queries}")
        except Exception as e:
            logger.error(f"❌ Ошибка получения информации о боте: {e}")
            return False
        
        # Шаг 2: Проверяем статус webhook
        logger.info("\n2️⃣ Проверка статуса webhook:")
        try:
            webhook_info = await bot.get_webhook_info()
            logger.info(f"   URL: {webhook_info.url or 'Не установлен'}")
            logger.info(f"   Ожидающие обновления: {webhook_info.pending_update_count}")
            logger.info(f"   Последняя ошибка: {webhook_info.last_error_message or 'Нет'}")
            logger.info(f"   Дата последней ошибки: {webhook_info.last_error_date or 'Нет'}")
            logger.info(f"   Максимальные соединения: {webhook_info.max_connections}")
            logger.info(f"   Разрешенные обновления: {webhook_info.allowed_updates or 'Все'}")
            
            if webhook_info.url:
                logger.warning("⚠️  WEBHOOK УСТАНОВЛЕН! Это может быть причиной конфликта.")
                logger.info("   Удаляем webhook...")
                await bot.delete_webhook(drop_pending_updates=True)
                logger.info("✅ Webhook удален")
            else:
                logger.info("✅ Webhook не установлен (polling режим)")
                
        except Exception as e:
            logger.error(f"❌ Ошибка проверки webhook: {e}")
        
        # Шаг 3: Пытаемся получить обновления для проверки конфликта
        logger.info("\n3️⃣ Тест получения обновлений:")
        try:
            logger.info("   Попытка получить обновления...")
            updates = await asyncio.wait_for(
                bot.get_updates(limit=1, timeout=1), 
                timeout=5
            )
            logger.info(f"✅ Получено {len(updates)} обновлений без конфликта")
            
            # Если есть обновления, очищаем их
            if updates:
                last_update_id = updates[-1].update_id
                await bot.get_updates(offset=last_update_id + 1, limit=1, timeout=1)
                logger.info(f"   Очищены обновления до ID {last_update_id}")
            
        except asyncio.TimeoutError:
            logger.info("⏰ Таймаут при получении обновлений (нормально для пустой очереди)")
        except Exception as e:
            if "Conflict" in str(e):
                logger.error(f"❌ КОНФЛИКТ ОБНАРУЖЕН: {e}")
                logger.error("   Это означает что где-то еще активен процесс получения обновлений!")
                return False
            else:
                logger.error(f"❌ Другая ошибка: {e}")
        
        # Шаг 4: Дополнительная очистка
        logger.info("\n4️⃣ Дополнительная очистка:")
        try:
            # Удаляем webhook повторно
            await bot.delete_webhook(drop_pending_updates=True)
            logger.info("✅ Webhook удален повторно")
            
            # Ждем и пробуем еще раз
            await asyncio.sleep(3)
            
            # Финальная проверка
            logger.info("   Финальная проверка...")
            updates = await asyncio.wait_for(
                bot.get_updates(limit=1, timeout=1), 
                timeout=5
            )
            logger.info(f"✅ Финальная проверка прошла успешно ({len(updates)} обновлений)")
            
        except asyncio.TimeoutError:
            logger.info("✅ Финальная проверка: таймаут (это нормально)")
        except Exception as e:
            if "Conflict" in str(e):
                logger.error(f"❌ КОНФЛИКТ ВСЕ ЕЩЕ ЕСТЬ: {e}")
                return False
            else:
                logger.warning(f"⚠️  Предупреждение: {e}")
        
        logger.info("\n🎉 Диагностика завершена успешно!")
        logger.info("   Бот должен работать в polling режиме без конфликтов.")
        return True
        
    except Exception as e:
        logger.error(f"❌ Критическая ошибка диагностики: {e}")
        return False
    finally:
        await bot.session.close()

if __name__ == "__main__":
    success = asyncio.run(diagnose_telegram_bot())
    if success:
        print("\n✅ Диагностика успешна! Можно запускать бота.")
    else:
        print("\n❌ Обнаружены проблемы. Проверьте логи выше.")
        print("💡 Возможные решения:")
        print("   1. Подождите 5-10 минут и попробуйте снова")
        print("   2. Проверьте, не запущен ли бот где-то еще")
        print("   3. Убедитесь что токен используется только в одном месте")