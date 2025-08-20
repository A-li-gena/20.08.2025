#!/usr/bin/env python3
"""
Тестовый скрипт для проверки настроек бота
"""

import os
import asyncio
from dotenv import load_dotenv

def check_env():
    """Проверяет переменные окружения"""
    print("🔍 Проверка настроек...")
    
    load_dotenv()
    
    # Проверяем BOT_TOKEN
    bot_token = os.getenv('BOT_TOKEN')
    if not bot_token or bot_token == 'your_bot_token_here':
        print("❌ BOT_TOKEN не настроен!")
        print("📝 Отредактируйте файл .env")
        return False
    else:
        print(f"✅ BOT_TOKEN: {'*' * 20}...{bot_token[-5:]}")
    
    # Проверяем WEBAPP_URL
    webapp_url = os.getenv('WEBAPP_URL', 'https://yourdomain.com')
    if webapp_url == 'https://yourdomain.com':
        print("⚠️  WEBAPP_URL: не настроен (Web App будет отключен)")
    else:
        print(f"✅ WEBAPP_URL: {webapp_url}")
    
    return True

async def test_connection():
    """Тестирует соединение с Telegram API"""
    print("\n🤖 Тестирование соединения с Telegram...")
    
    try:
        from aiogram import Bot
        bot_token = os.getenv('BOT_TOKEN')
        bot = Bot(token=bot_token)
        
        # Получаем информацию о боте
        me = await bot.get_me()
        print(f"✅ Подключение успешно!")
        print(f"🤖 Имя бота: {me.first_name}")
        print(f"📝 Username: @{me.username}")
        
        await bot.session.close()
        return True
        
    except Exception as e:
        print(f"❌ Ошибка подключения: {e}")
        return False

def check_database():
    """Проверяет базу данных"""
    print("\n🗃️  Проверка базы данных...")
    
    try:
        from database import Database
        db = Database()
        print("✅ Database модуль загружен успешно")
        return True
    except Exception as e:
        print(f"❌ Ошибка базы данных: {e}")
        return False

def check_webapp_files():
    """Проверяет файлы веб-приложения"""
    print("\n🌐 Проверка файлов веб-приложения...")
    
    webapp_dir = 'webapp'
    required_files = ['index.html', 'styles.css', 'script.js']
    
    if not os.path.exists(webapp_dir):
        print(f"❌ Папка '{webapp_dir}' не найдена")
        return False
    
    missing_files = []
    for file in required_files:
        if not os.path.exists(os.path.join(webapp_dir, file)):
            missing_files.append(file)
    
    if missing_files:
        print(f"❌ Отсутствуют файлы: {', '.join(missing_files)}")
        return False
    
    print("✅ Все файлы веб-приложения найдены")
    return True

async def main():
    """Главная функция тестирования"""
    print("""
╔══════════════════════════════════════════════════════════════╗
║                    🧪 Тест настроек бота                    ║
╚══════════════════════════════════════════════════════════════╝
""")
    
    all_good = True
    
    # Проверяем настройки
    if not check_env():
        all_good = False
    
    # Проверяем подключение (только если токен настроен)
    bot_token = os.getenv('BOT_TOKEN')
    if bot_token and bot_token != 'your_bot_token_here':
        if not await test_connection():
            all_good = False
    
    # Проверяем базу данных
    if not check_database():
        all_good = False
    
    # Проверяем веб-приложение
    if not check_webapp_files():
        print("⚠️  Веб-приложение может работать некорректно")
    
    print(f"\n{'='*60}")
    
    if all_good:
        print("🎉 Все проверки прошли успешно!")
        print("\n🚀 Готово к запуску:")
        print("• Только бот: python main_no_webapp.py")
        print("• Бот + Web App: python run_with_webapp.py")
    else:
        print("❌ Обнаружены проблемы в настройках")
        print("\n📝 Проверьте:")
        print("• Файл .env настроен правильно")
        print("• BOT_TOKEN получен от @BotFather")
        print("• Все зависимости установлены: pip install -r requirements.txt")

if __name__ == '__main__':
    asyncio.run(main())