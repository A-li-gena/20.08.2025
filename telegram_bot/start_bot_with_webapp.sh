#!/bin/bash

echo "🌐 Запуск Telegram бота С веб-приложением"
echo "======================================="
echo ""
echo "⚠️  Для работы веб-приложения нужен HTTPS URL!"
echo "💡 Используйте ngrok или аналогичный сервис для тестирования"
echo ""

# Проверяем что токен настроен
if grep -q "your_bot_token_here" .env; then
    echo "❌ ОШИБКА: Не настроен BOT_TOKEN!"
    echo "📝 Откройте файл .env и замените 'your_bot_token_here' на токен вашего бота"
    echo ""
    exit 1
fi

# Проверяем настройку веб-приложения
if grep -q "https://yourdomain.com" .env; then
    echo "⚠️  ПРЕДУПРЕЖДЕНИЕ: WEBAPP_URL не настроен!"
    echo "🔧 Кнопки веб-приложения будут скрыты"
    echo "📝 Для включения Web App настройте WEBAPP_URL в .env файле"
    echo ""
    echo "Продолжить? (y/n)"
    read -r response
    if [[ ! "$response" =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

echo "🚀 Запускаю бота с веб-сервером..."
python3 run_with_webapp.py