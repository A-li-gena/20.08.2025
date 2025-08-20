# main_no_webapp.py - Запуск бота БЕЗ веб-приложения
import asyncio
from bot_no_webapp import main

if __name__ == '__main__':
    print("🤖 Запускаю Telegram бота БЕЗ веб-приложения...")
    print("📱 Будет работать только через Telegram интерфейс")
    print("🚀 Бот готов к работе!")
    asyncio.run(main())