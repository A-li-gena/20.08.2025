import aiosqlite
import asyncio
from datetime import datetime, timedelta
import uuid
import json

class Database:
    def __init__(self, db_path="bot.db"):
        self.db_path = db_path

    async def init_db(self):
        async with aiosqlite.connect(self.db_path) as db:
            # Таблица пользователей (расширенная)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    phone TEXT,
                    registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    notifications BOOLEAN DEFAULT 1,
                    is_active BOOLEAN DEFAULT 1,
                    role TEXT DEFAULT 'worker',
                    is_verified BOOLEAN DEFAULT 0,
                    completed_tasks INTEGER DEFAULT 0,
                    rating REAL DEFAULT 5.0,
                    skip_count INTEGER DEFAULT 0,
                    balance REAL DEFAULT 0.0,
                    vacation_start DATE NULL,
                    vacation_end DATE NULL,
                    referral_code TEXT,
                    referred_by TEXT,
                    bonus_points INTEGER DEFAULT 0
                )
            """)
            
            # Таблица заданий (расширенная)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT,
                    customer_price INTEGER,
                    worker_price INTEGER,
                    location TEXT,
                    metro_station TEXT,
                    category TEXT,
                    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    work_date DATE,
                    work_time TEXT,
                    hours_count INTEGER DEFAULT 8,
                    workers_needed INTEGER DEFAULT 1,
                    roles_needed TEXT,
                    status TEXT DEFAULT 'pending',
                    customer_id INTEGER,
                    verified_only BOOLEAN DEFAULT 0,
                    is_urgent BOOLEAN DEFAULT 0,
                    admin_notes TEXT,
                    moderated_by INTEGER,
                    moderated_at TIMESTAMP,
                    FOREIGN KEY (customer_id) REFERENCES users (user_id),
                    FOREIGN KEY (moderated_by) REFERENCES users (user_id)
                )
            """)
            
            # Таблица откликов (расширенная)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS responses (
                    id TEXT PRIMARY KEY,
                    user_id INTEGER,
                    task_id TEXT,
                    response_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'pending',
                    on_site BOOLEAN DEFAULT 0,
                    completed BOOLEAN DEFAULT 0,
                    photo_report TEXT,
                    customer_rating INTEGER,
                    worker_rating INTEGER,
                    FOREIGN KEY (user_id) REFERENCES users (user_id),
                    FOREIGN KEY (task_id) REFERENCES tasks (id)
                )
            """)

            # Таблица чатов
            await db.execute("""
                CREATE TABLE IF NOT EXISTS chats (
                    id TEXT PRIMARY KEY,
                    task_id TEXT,
                    chat_type TEXT,
                    participants TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (task_id) REFERENCES tasks (id)
                )
            """)

            # Таблица сообщений
            await db.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    chat_id TEXT,
                    user_id INTEGER,
                    message TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (chat_id) REFERENCES chats (id),
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            """)

            # Таблица напоминаний
            await db.execute("""
                CREATE TABLE IF NOT EXISTS reminders (
                    id TEXT PRIMARY KEY,
                    user_id INTEGER,
                    title TEXT,
                    description TEXT,
                    reminder_date DATETIME,
                    is_sent BOOLEAN DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            """)

            # Таблица статистики
            await db.execute("""
                CREATE TABLE IF NOT EXISTS user_stats (
                    user_id INTEGER PRIMARY KEY,
                    total_earnings REAL DEFAULT 0.0,
                    tasks_completed INTEGER DEFAULT 0,
                    avg_rating REAL DEFAULT 5.0,
                    current_week_earnings REAL DEFAULT 0.0,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            """)

            # Таблица настроек системы
            await db.execute("""
                CREATE TABLE IF NOT EXISTS system_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT,
                    description TEXT
                )
            """)
            
            await db.commit()
            
            # Добавляем настройки по умолчанию
            await self.add_default_settings()
            # Добавляем тестовые задания
            await self.add_sample_tasks()

    async def add_default_settings(self):
        """Добавить настройки системы по умолчанию"""
        settings = [
            ("bonus_per_5_tasks", "1000", "Бонус за 5 заданий"),
            ("verified_tasks_threshold", "10", "Количество заданий для статуса проверенный"),
            ("early_withdrawal_fee", "25", "Комиссия за досрочный вывод (%)"),
            ("referral_bonus_percent", "5", "Процент реферальной программы"),
            ("rating_decrease_per_skip", "1", "Снижение рейтинга за пропуск")
        ]
        
        async with aiosqlite.connect(self.db_path) as db:
            for key, value, description in settings:
                await db.execute("""
                    INSERT OR IGNORE INTO system_settings (key, value, description)
                    VALUES (?, ?, ?)
                """, (key, value, description))
            await db.commit()

    async def add_user(self, user_id, username=None, first_name=None, role='worker'):
        """Добавить пользователя"""
        referral_code = str(uuid.uuid4())[:8]
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT OR REPLACE INTO users (user_id, username, first_name, role, referral_code)
                VALUES (?, ?, ?, ?, ?)
            """, (user_id, username, first_name, role, referral_code))
            
            # Создаем статистику пользователя
            await db.execute("""
                INSERT OR IGNORE INTO user_stats (user_id)
                VALUES (?)
            """, (user_id,))
            await db.commit()

    async def get_user(self, user_id):
        """Получить пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT * FROM users WHERE user_id = ?
            """, (user_id,))
            return await cursor.fetchone()

    async def set_user_role(self, user_id, role):
        """Установить роль пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                UPDATE users SET role = ? WHERE user_id = ?
            """, (role, user_id))
            await db.commit()

    async def update_user_notifications(self, user_id, notifications):
        """Обновить настройки уведомлений"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                UPDATE users SET notifications = ? WHERE user_id = ?
            """, (notifications, user_id))
            await db.commit()

    async def set_vacation(self, user_id, start_date, end_date):
        """Установить отпуск для пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                UPDATE users SET vacation_start = ?, vacation_end = ? WHERE user_id = ?
            """, (start_date, end_date, user_id))
            await db.commit()

    async def is_user_on_vacation(self, user_id):
        """Проверить, в отпуске ли пользователь"""
        user = await self.get_user(user_id)
        if not user or not user[14] or not user[15]:  # vacation_start, vacation_end
            return False
        
        today = datetime.now().date()
        vacation_start = datetime.strptime(user[14], "%Y-%m-%d").date()
        vacation_end = datetime.strptime(user[15], "%Y-%m-%d").date()
        
        return vacation_start <= today <= vacation_end

    async def create_task(self, task_data):
        """Создать новое задание"""
        task_id = str(uuid.uuid4())
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO tasks (
                    id, title, description, customer_price, worker_price, location, 
                    metro_station, category, work_date, work_time, hours_count, 
                    workers_needed, roles_needed, customer_id, verified_only
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                task_id, task_data['title'], task_data['description'], 
                task_data.get('customer_price', 0), task_data.get('worker_price', 0),
                task_data['location'], task_data.get('metro_station', ''),
                task_data['category'], task_data['work_date'], task_data['work_time'],
                task_data.get('hours_count', 8), task_data.get('workers_needed', 1),
                json.dumps(task_data.get('roles_needed', [])), task_data['customer_id'],
                task_data.get('verified_only', False)
            ))
            await db.commit()
        return task_id

    async def moderate_task(self, task_id, moderator_id, customer_price, worker_price, admin_notes=None):
        """Промодерировать задание"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                UPDATE tasks SET 
                    customer_price = ?, worker_price = ?, status = 'moderated',
                    moderated_by = ?, moderated_at = CURRENT_TIMESTAMP, admin_notes = ?
                WHERE id = ?
            """, (customer_price, worker_price, moderator_id, admin_notes, task_id))
            await db.commit()

    async def get_tasks(self, limit=10, status='moderated', user_id=None):
        """Получить список заданий"""
        async with aiosqlite.connect(self.db_path) as db:
            query = """
                SELECT * FROM tasks WHERE status = ? 
                ORDER BY created_date DESC LIMIT ?
            """
            params = [status, limit]
            
            # Фильтр для пользователей в отпуске
            if user_id and await self.is_user_on_vacation(user_id):
                return []
            
            cursor = await db.execute(query, params)
            return await cursor.fetchall()

    async def get_task(self, task_id):
        """Получить задание по ID"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT * FROM tasks WHERE id = ?
            """, (task_id,))
            return await cursor.fetchone()

    async def add_response(self, user_id, task_id):
        """Добавить отклик на задание"""
        response_id = str(uuid.uuid4())
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT OR REPLACE INTO responses (id, user_id, task_id)
                VALUES (?, ?, ?)
            """, (response_id, user_id, task_id))
            await db.commit()
        return response_id

    async def get_user_responses(self, user_id):
        """Получить отклики пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT r.*, t.title, t.worker_price, t.location 
                FROM responses r
                JOIN tasks t ON r.task_id = t.id
                WHERE r.user_id = ?
                ORDER BY r.response_date DESC
            """, (user_id,))
            return await cursor.fetchall()

    async def add_reminder(self, user_id, title, description, reminder_date):
        """Добавить напоминание"""
        reminder_id = str(uuid.uuid4())
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO reminders (id, user_id, title, description, reminder_date)
                VALUES (?, ?, ?, ?, ?)
            """, (reminder_id, user_id, title, description, reminder_date))
            await db.commit()
        return reminder_id

    async def get_user_reminders(self, user_id):
        """Получить напоминания пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT * FROM reminders 
                WHERE user_id = ? AND reminder_date > CURRENT_TIMESTAMP
                ORDER BY reminder_date ASC
            """, (user_id,))
            return await cursor.fetchall()

    def get_connection(self):
        """Получить соединение с базой данных"""
        return aiosqlite.connect(self.db_path)

    async def add_sample_tasks(self):
        """Добавить примерные задания"""
        sample_tasks = [
            {
                'title': 'Погрузка мебели',
                'description': 'Требуется погрузить мебель в грузовик. Работа на 4 часа.',
                'customer_price': 3000,
                'worker_price': 2500,
                'location': 'Центральный район',
                'metro_station': 'Невский проспект',
                'category': 'Грузчик',
                'work_date': (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d'),
                'work_time': '10:00',
                'hours_count': 4,
                'workers_needed': 2,
                'roles_needed': ['Грузчик'],
                'customer_id': 123456789,
                'verified_only': False
            },
            {
                'title': 'Переезд квартиры',
                'description': 'Переезд 2-комнатной квартиры. Есть лифт.',
                'customer_price': 5000,
                'worker_price': 4000,
                'location': 'Василеостровский район',
                'metro_station': 'Василеостровская',
                'category': 'Грузчик',
                'work_date': (datetime.now() + timedelta(days=2)).strftime('%Y-%m-%d'),
                'work_time': '09:00',
                'hours_count': 6,
                'workers_needed': 3,
                'roles_needed': ['Грузчик'],
                'customer_id': 123456789,
                'verified_only': False
            },
            {
                'title': 'Доставка стройматериалов',
                'description': 'Доставка и разгрузка стройматериалов на стройплощадку.',
                'customer_price': 4000,
                'worker_price': 3200,
                'location': 'Приморский район',
                'metro_station': 'Горный институт',
                'category': 'Грузчик',
                'work_date': (datetime.now() + timedelta(days=3)).strftime('%Y-%m-%d'),
                'work_time': '08:00',
                'hours_count': 8,
                'workers_needed': 4,
                'roles_needed': ['Грузчик'],
                'customer_id': 123456789,
                'verified_only': True
            }
        ]
        
        async with aiosqlite.connect(self.db_path) as db:
            # Проверяем, есть ли уже задания
            cursor = await db.execute("SELECT COUNT(*) FROM tasks")
            count = await cursor.fetchone()
            
            if count[0] == 0:  # Если заданий нет, добавляем примерные
                for task_data in sample_tasks:
                    task_id = str(uuid.uuid4())
                    await db.execute("""
                        INSERT INTO tasks (
                            id, title, description, customer_price, worker_price, location, 
                            metro_station, category, work_date, work_time, hours_count, 
                            workers_needed, roles_needed, customer_id, verified_only, status
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'moderated')
                    """, (
                        task_id, task_data['title'], task_data['description'], 
                        task_data['customer_price'], task_data['worker_price'],
                        task_data['location'], task_data['metro_station'],
                        task_data['category'], task_data['work_date'], task_data['work_time'],
                        task_data['hours_count'], task_data['workers_needed'],
                        json.dumps(task_data['roles_needed']), task_data['customer_id'],
                        task_data['verified_only']
                    ))
                await db.commit()