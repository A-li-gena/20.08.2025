#!/usr/bin/env python3
"""
Простой скрипт запуска Telegram бота MoveSPB
Автоматически решает проблемы с конфликтами
"""

import os
import asyncio
import subprocess
import sys
from pathlib import Path

def check_requirements():
    """Проверка зависимостей"""
    print("🔍 Проверка зависимостей...")
    
    try:
        import aiogram
        import aiosqlite
        from dotenv import load_dotenv
        print("✅ Все зависимости установлены")
        return True
    except ImportError as e:
        print(f"❌ Отсутствует зависимость: {e}")
        print("💡 Установите: pip install -r requirements.txt")
        return False

def check_token():
    """Проверка токена бота"""
    print("🔑 Проверка токена бота...")
    
    from dotenv import load_dotenv
    load_dotenv()
    
    token = os.getenv('BOT_TOKEN')
    if not token:
        print("❌ BOT_TOKEN не найден в .env файле!")
        return False
    
    if len(token) < 40:
        print("❌ Токен выглядит некорректно!")
        return False
    
    print(f"✅ Токен найден: {token[:10]}...{token[-10:]}")
    return True

def cleanup_old_processes():
    """Очистка старых процессов бота"""
    print("🧹 Очистка старых процессов...")
    
    try:
        # Убиваем старые процессы более агрессивно
        subprocess.run(['pkill', '-9', '-f', 'bot.py'], capture_output=True)
        subprocess.run(['pkill', '-9', '-f', 'bot_manual.py'], capture_output=True)  
        subprocess.run(['pkill', '-9', '-f', 'bot_webhook.py'], capture_output=True)
        subprocess.run(['pkill', '-9', '-f', 'python.*bot'], capture_output=True)
        
        # Удаляем lock файлы
        for lock_file in Path('.').glob('*.lock'):
            lock_file.unlink()
            print(f"   Удален {lock_file}")
        
        # Дополнительная пауза
        import time
        time.sleep(2)
        
        print("✅ Очистка завершена")
        return True
    except Exception as e:
        print(f"⚠️ Предупреждение при очистке: {e}")
        return True

async def test_api_connection():
    """Тест подключения к API"""
    print("🔗 Тестирование подключения к Telegram API...")
    
    try:
        from aiogram import Bot
        from dotenv import load_dotenv
        
        load_dotenv()
        bot = Bot(token=os.getenv('BOT_TOKEN'))
        
        bot_info = await bot.get_me()
        print(f"✅ Подключение успешно: @{bot_info.username}")
        
        await bot.session.close()
        return True
    except Exception as e:
        print(f"❌ Ошибка подключения: {e}")
        return False

def start_bot():
    """Запуск бота"""
    print("🚀 Запуск бота MoveSPB...")
    
    try:
        # Запускаем основной бот
        result = subprocess.run([
            sys.executable, 'bot.py'
        ], capture_output=False, text=True)
        
        return result.returncode == 0
    except Exception as e:
        print(f"❌ Ошибка запуска: {e}")
        return False

async def main():
    """Главная функция"""
    print("🎯 MoveSPB Telegram Bot - Автозапуск")
    print("=" * 50)
    
    # Проверки
    if not check_requirements():
        return False
    
    if not check_token():
        return False
    
    cleanup_old_processes()
    
    if not await test_api_connection():
        return False
    
    print("\n🎉 Все проверки пройдены! Запускаем бота...")
    print("=" * 50)
    
    # Запускаем бота
    return start_bot()

if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        if success:
            print("\n✅ Бот запущен успешно!")
        else:
            print("\n❌ Ошибка при запуске бота")
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n⌨️ Запуск прерван пользователем")
    except Exception as e:
        print(f"\n❌ Критическая ошибка: {e}")
        sys.exit(1)