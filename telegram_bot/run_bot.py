#!/usr/bin/env python3
"""
Простой запуск бота в фоновом режиме
"""

import asyncio
import logging
import os
import sys
from bot import main

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('bot_run.log')
    ]
)

logger = logging.getLogger(__name__)

if __name__ == '__main__':
    try:
        logger.info("🎯 Запуск MoveSPB Telegram Bot (фоновый режим)...")
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("⌨️ Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"❌ Ошибка: {e}")
        sys.exit(1)