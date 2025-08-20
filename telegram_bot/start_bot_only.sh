#!/bin/bash

echo "🤖 Запуск Telegram бота БЕЗ веб-приложения"
echo "======================================"
echo ""
echo "✅ Этот режим работает сразу после настройки токена"
echo "📱 Только Telegram интерфейс, без веб-страниц"
echo ""

# Проверяем что токен настроен
if grep -q "your_bot_token_here" .env; then
    echo "❌ ОШИБКА: Не настроен BOT_TOKEN!"
    echo "📝 Откройте файл .env и замените 'your_bot_token_here' на токен вашего бота"
    echo ""
    exit 1
fi

echo "🚀 Запускаю бота..."
python3 main_no_webapp.py