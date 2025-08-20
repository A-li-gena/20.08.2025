import aiosqlite
import asyncio
from datetime import datetime

class Database:
    def __init__(self, db_path="bot.db"):
        self.db_path = db_path

    async def init_db(self):
        async with aiosqlite.connect(self.db_path) as db:
            # Таблица пользователей
            await db.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    phone TEXT,
                    registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    notifications BOOLEAN DEFAULT 1,
                    is_active BOOLEAN DEFAULT 1
                )
            """)
            
            # Таблица заданий
            await db.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT,
                    price INTEGER,
                    location TEXT,
                    category TEXT,
                    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN DEFAULT 1
                )
            """)
            
            # Таблица откликов
            await db.execute("""
                CREATE TABLE IF NOT EXISTS responses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    task_id INTEGER,
                    response_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'pending',
                    FOREIGN KEY (user_id) REFERENCES users (user_id),
                    FOREIGN KEY (task_id) REFERENCES tasks (id)
                )
            """)
            
            await db.commit()
            
            # Добавляем тестовые задания
            await self.add_sample_tasks()

    async def add_user(self, user_id, username=None, first_name=None):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT OR REPLACE INTO users (user_id, username, first_name)
                VALUES (?, ?, ?)
            """, (user_id, username, first_name))
            await db.commit()

    async def get_user(self, user_id):
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT * FROM users WHERE user_id = ?
            """, (user_id,))
            return await cursor.fetchone()

    async def update_user_notifications(self, user_id, notifications):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                UPDATE users SET notifications = ? WHERE user_id = ?
            """, (notifications, user_id))
            await db.commit()

    async def get_tasks(self, limit=10):
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT * FROM tasks WHERE is_active = 1 
                ORDER BY created_date DESC LIMIT ?
            """, (limit,))
            return await cursor.fetchall()

    async def get_task(self, task_id):
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT * FROM tasks WHERE id = ?
            """, (task_id,))
            return await cursor.fetchone()

    async def add_response(self, user_id, task_id):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT OR REPLACE INTO responses (user_id, task_id)
                VALUES (?, ?)
            """, (user_id, task_id))
            await db.commit()

    async def get_user_responses(self, user_id):
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                SELECT r.*, t.title, t.price, t.location 
                FROM responses r
                JOIN tasks t ON r.task_id = t.id
                WHERE r.user_id = ?
                ORDER BY r.response_date DESC
            """, (user_id,))
            return await cursor.fetchall()

    async def add_sample_tasks(self):
        """Добавляем тестовые задания с исправлениями из задач 19, 20"""
        sample_tasks = [
            ("Переезд 1-комнатной квартиры", "Нужна помощь с переездом из центра в спальный район. Мебель: диван, шкаф, стол, холодильник.", 8000, "СПб, Центральный → Приморский", "Переезды"),
            ("Грузчики на склад", "Требуются грузчики для разгрузки фуры с товаром. Работа на 4-5 часов.", 2500, "СПб, Московский район", "Грузчики"),
            ("Сборка мебели IKEA", "Нужно собрать кухонный гарнитур и шкаф-купе. Все инструменты есть.", 4000, "СПб, Василеостровский", "Сборка мебели"),
            ("Переезд офиса", "Переезд небольшого офиса: столы, стулья, оргтехника. Аккуратность обязательна.", 15000, "СПб, Невский → Фрунзенский", "Переезды"),
            ("Погрузка стройматериалов", "Погрузка кирпича и блоков в грузовик. Тяжелая физическая работа.", 3000, "СПб, Красносельский", "Грузчики"),
            # Задание с новой станцией метро "Горный институт" (задача 19)
            ("Разгрузка фуры возле метро", "Разгрузка товара с фуры. Работа на 3-4 часа.", 3500, "СПб, м. Горный институт", "Грузчики"),
            # Задание возле исправленной станции "Чёрная речка" (задача 20)
            ("Переезд квартиры на Чёрной речке", "Переезд 2-комнатной квартиры. Есть лифт в обоих домах.", 9000, "СПб, м. Чёрная речка", "Переезды"),
        ]
        
        async with aiosqlite.connect(self.db_path) as db:
            for task in sample_tasks:
                await db.execute("""
                    INSERT OR IGNORE INTO tasks (title, description, price, location, category)
                    VALUES (?, ?, ?, ?, ?)
                """, task)
            await db.commit()
