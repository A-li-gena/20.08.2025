#!/usr/bin/env python3
"""
Запуск бота с веб-приложением

Этот скрипт запускает:
1. Веб-сервер для статических файлов Web App
2. Telegram бота с поддержкой Web App

Для работы Web App нужен HTTPS URL!
"""

import asyncio
import subprocess
import threading
import time
import os
import signal
import sys
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

def start_web_server():
    """Запускает веб-сервер в отдельном процессе"""
    print("🌐 Запускаю веб-сервер...")
    try:
        return subprocess.Popen([
            sys.executable, 'server_fixed.py'
        ], cwd=os.path.dirname(os.path.abspath(__file__)))
    except Exception as e:
        print(f"❌ Ошибка запуска веб-сервера: {e}")
        return None

def start_bot():
    """Запускает Telegram бота"""
    print("🤖 Запускаю Telegram бота...")
    from bot import main
    return asyncio.run(main())

def signal_handler(signum, frame):
    """Обработчик сигналов для корректного завершения"""
    print(f"\n🛑 Получен сигнал {signum}, завершаю работу...")
    sys.exit(0)

def main():
    """Главная функция"""
    print("""
╔══════════════════════════════════════════════════════════════╗
║                   🎯 MoveSPB Bot + Web App                   ║
║                                                              ║
║  🤖 Telegram бот + 🌐 Веб-приложение                        ║
╚══════════════════════════════════════════════════════════════╝

🔧 Настройка:
""")
    
    # Проверяем настройки
    bot_token = os.getenv('BOT_TOKEN')
    webapp_url = os.getenv('WEBAPP_URL', 'https://yourdomain.com')
    
    if not bot_token:
        print("❌ Ошибка: BOT_TOKEN не найден в .env файле")
        print("📝 Создайте .env файл по примеру .env.example")
        return
    
    print(f"✅ BOT_TOKEN: {'*' * 20}...{bot_token[-5:]}")
    
    if webapp_url == 'https://yourdomain.com':
        print(f"⚠️  WEBAPP_URL: {webapp_url} (по умолчанию)")
        print("💡 Для работы Web App замените на реальный HTTPS URL в .env")
    else:
        print(f"✅ WEBAPP_URL: {webapp_url}")
    
    print("\n🚀 Запуск сервисов...")
    
    # Настраиваем обработчики сигналов
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    web_server_process = None
    
    try:
        # Запускаем веб-сервер
        web_server_process = start_web_server()
        if web_server_process:
            print("✅ Веб-сервер запущен")
            time.sleep(2)  # Даём серверу время на запуск
        
        # Запускаем бота
        print("🚀 Все сервисы готовы!")
        start_bot()
        
    except KeyboardInterrupt:
        print("\n🛑 Завершение работы...")
    except Exception as e:
        print(f"❌ Ошибка: {e}")
    finally:
        # Останавливаем веб-сервер
        if web_server_process:
            print("🛑 Останавливаю веб-сервер...")
            web_server_process.terminate()
            web_server_process.wait()
        
        print("👋 Работа завершена")

if __name__ == '__main__':
    main()