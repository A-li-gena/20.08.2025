import http.server
import socketserver
import os
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Проверяем и создаем папку
webapp_dir = 'webapp'
if not os.path.exists(webapp_dir):
    print(f"Папка '{webapp_dir}' не найдена, создаю...")
    os.makedirs(webapp_dir)
    print(f"Создана папка '{webapp_dir}'. Поместите в неё HTML/CSS/JS файлы")
else:
    print(f"Найдена папка '{webapp_dir}'")

# Переходим в папку
os.chdir(webapp_dir)
print(f"Текущая рабочая директория: {os.getcwd()}")

# Получаем настройки из переменных окружения
PORT = int(os.getenv('SERVER_PORT', 8000))
HOST = os.getenv('SERVER_HOST', '0.0.0.0')

class CustomHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        # Добавляем заголовки для CORS и безопасности
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        # Заголовки для безопасности при использовании в Telegram Web App
        self.send_header('X-Frame-Options', 'ALLOWALL')
        self.send_header('Content-Security-Policy', "frame-ancestors 'self' https://web.telegram.org")
        super().end_headers()
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()
    
    def log_message(self, format, *args):
        print(f"[{self.address_string()}] {format % args}")

Handler = CustomHTTPRequestHandler

print(f"""
🌐 Веб-сервер для Telegram Web App

🚀 Сервер запускается...
📍 Адрес: http://{HOST}:{PORT}
📁 Папка: {os.getcwd()}
📋 Файлы: {os.listdir('.')}

⚠️  ВАЖНО:
   - Для Telegram Web Apps нужен HTTPS URL
   - Настройте WEBAPP_URL в .env файле
   - Используйте ngrok или аналогичный сервис для тестирования

⏹️  Для остановки: Ctrl+C
""")

try:
    with socketserver.TCPServer((HOST, PORT), Handler) as httpd:
        httpd.serve_forever()
except KeyboardInterrupt:
    print("\n🛑 Сервер остановлен")
except Exception as e:
    print(f"❌ Ошибка запуска сервера: {e}")