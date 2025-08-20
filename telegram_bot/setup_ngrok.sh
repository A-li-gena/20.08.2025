#!/bin/bash

echo "🌐 Настройка ngrok для тестирования веб-приложения"
echo "=================================================="
echo ""
echo "Этот скрипт поможет настроить ngrok для тестирования Telegram Web App"
echo ""

# Проверяем что ngrok установлен
if ! command -v ngrok &> /dev/null; then
    echo "❌ ngrok не найден!"
    echo ""
    echo "📥 Установите ngrok:"
    echo "1. Перейдите на https://ngrok.com/download"
    echo "2. Скачайте и установите ngrok"
    echo "3. Зарегистрируйтесь и получите токен"
    echo "4. Выполните: ngrok config add-authtoken YOUR_TOKEN"
    echo ""
    exit 1
fi

echo "✅ ngrok найден"
echo ""
echo "🚀 Запускаю ngrok туннель на порт 8000..."
echo "📝 Скопируйте HTTPS URL и добавьте в .env файл как WEBAPP_URL"
echo ""
echo "Нажмите Ctrl+C для остановки"
echo ""

ngrok http 8000