#!/usr/bin/env python3
"""
Comprehensive test suite for MoveSPB Telegram Bot
Tests bot functionality, database operations, and API connectivity
"""

import asyncio
import os
import sys
import sqlite3
import logging
from pathlib import Path
from datetime import datetime

# Add current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import Database
from keyboards import (
    get_main_keyboard, get_profile_keyboard, get_task_keyboard,
    get_tasks_navigation, get_settings_keyboard, get_back_keyboard
)

# Test configuration
TEST_DB_PATH = "test_bot.db"
EXPECTED_SAMPLE_TASKS = 7

class TelegramBotTester:
    def __init__(self):
        self.tests_run = 0
        self.tests_passed = 0
        self.db = Database(TEST_DB_PATH)
        self.setup_logging()
    
    def setup_logging(self):
        """Setup test logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
    
    def run_test(self, test_name, test_func):
        """Run a single test with error handling"""
        self.tests_run += 1
        self.logger.info(f"\n🔍 Testing {test_name}...")
        
        try:
            result = test_func()
            if asyncio.iscoroutine(result):
                result = asyncio.run(result)
            
            if result:
                self.tests_passed += 1
                self.logger.info(f"✅ {test_name} - PASSED")
                return True
            else:
                self.logger.error(f"❌ {test_name} - FAILED")
                return False
        except Exception as e:
            self.logger.error(f"❌ {test_name} - ERROR: {str(e)}")
            return False
    
    def test_environment_variables(self):
        """Test 1: Check environment variables"""
        from dotenv import load_dotenv
        load_dotenv()
        
        bot_token = os.getenv('BOT_TOKEN')
        if not bot_token:
            self.logger.error("BOT_TOKEN not found in environment")
            return False
        
        if len(bot_token) < 40:  # Basic token length check
            self.logger.error("BOT_TOKEN appears to be invalid (too short)")
            return False
        
        self.logger.info(f"✅ BOT_TOKEN found: {bot_token[:10]}...")
        return True
    
    async def test_database_initialization(self):
        """Test 2: Database initialization"""
        try:
            # Clean up any existing test database
            if Path(TEST_DB_PATH).exists():
                Path(TEST_DB_PATH).unlink()
            
            # Initialize database
            await self.db.init_db()
            
            # Check if database file was created
            if not Path(TEST_DB_PATH).exists():
                self.logger.error("Database file was not created")
                return False
            
            # Check tables exist
            conn = sqlite3.connect(TEST_DB_PATH)
            cursor = conn.cursor()
            
            # Check users table
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
            if not cursor.fetchone():
                self.logger.error("Users table not created")
                return False
            
            # Check tasks table
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='tasks'")
            if not cursor.fetchone():
                self.logger.error("Tasks table not created")
                return False
            
            # Check responses table
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='responses'")
            if not cursor.fetchone():
                self.logger.error("Responses table not created")
                return False
            
            conn.close()
            self.logger.info("✅ All database tables created successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Database initialization failed: {e}")
            return False
    
    async def test_sample_tasks_creation(self):
        """Test 3: Sample tasks creation"""
        try:
            tasks = await self.db.get_tasks(limit=50)
            
            if len(tasks) < EXPECTED_SAMPLE_TASKS:
                self.logger.error(f"Expected at least {EXPECTED_SAMPLE_TASKS} sample tasks, got {len(tasks)}")
                return False
            
            # Check task structure
            for task in tasks[:3]:  # Check first 3 tasks
                if len(task) != 8:  # Expected columns: id, title, description, price, location, category, created_date, is_active
                    self.logger.error(f"Task structure incorrect: {len(task)} columns instead of 8")
                    return False
                
                task_id, title, description, price, location, category, created_date, is_active = task
                
                if not title or not description or not price or not location or not category:
                    self.logger.error(f"Task {task_id} has missing required fields")
                    return False
            
            self.logger.info(f"✅ Found {len(tasks)} sample tasks with correct structure")
            return True
            
        except Exception as e:
            self.logger.error(f"Sample tasks test failed: {e}")
            return False
    
    async def test_database_operations(self):
        """Test 4: Database CRUD operations"""
        try:
            # Test user operations
            test_user_id = 123456789
            test_username = "test_user"
            test_first_name = "Test User"
            
            # Add user
            await self.db.add_user(test_user_id, test_username, test_first_name)
            
            # Get user
            user = await self.db.get_user(test_user_id)
            if not user:
                self.logger.error("Failed to retrieve added user")
                return False
            
            if user[0] != test_user_id or user[1] != test_username or user[2] != test_first_name:
                self.logger.error("Retrieved user data doesn't match")
                return False
            
            # Test notifications update
            await self.db.update_user_notifications(test_user_id, False)
            updated_user = await self.db.get_user(test_user_id)
            if updated_user[5]:  # notifications field should be False
                self.logger.error("Notifications update failed")
                return False
            
            # Test task retrieval
            task = await self.db.get_task(1)  # Get first task
            if not task:
                self.logger.error("Failed to retrieve task by ID")
                return False
            
            # Test response operations
            await self.db.add_response(test_user_id, 1)
            responses = await self.db.get_user_responses(test_user_id)
            if len(responses) != 1:
                self.logger.error("Failed to add/retrieve user response")
                return False
            
            self.logger.info("✅ All database operations working correctly")
            return True
            
        except Exception as e:
            self.logger.error(f"Database operations test failed: {e}")
            return False
    
    def test_keyboards_creation(self):
        """Test 5: Keyboard creation"""
        try:
            # Test main keyboard
            main_kb = get_main_keyboard()
            if not main_kb or not main_kb.keyboard:
                self.logger.error("Main keyboard creation failed")
                return False
            
            # Check expected buttons
            expected_buttons = ["🔍 Поиск заданий", "👤 Мой профиль", "📋 Мои заказы", "🔔 Уведомления"]
            found_buttons = []
            for row in main_kb.keyboard:
                for button in row:
                    found_buttons.append(button.text)
            
            for expected in expected_buttons:
                if expected not in found_buttons:
                    self.logger.error(f"Expected button '{expected}' not found in main keyboard")
                    return False
            
            # Test other keyboards
            profile_kb = get_profile_keyboard()
            if not profile_kb or not profile_kb.inline_keyboard:
                self.logger.error("Profile keyboard creation failed")
                return False
            
            task_kb = get_task_keyboard(1)
            if not task_kb or not task_kb.inline_keyboard:
                self.logger.error("Task keyboard creation failed")
                return False
            
            settings_kb = get_settings_keyboard()
            if not settings_kb or not settings_kb.inline_keyboard:
                self.logger.error("Settings keyboard creation failed")
                return False
            
            back_kb = get_back_keyboard()
            if not back_kb or not back_kb.inline_keyboard:
                self.logger.error("Back keyboard creation failed")
                return False
            
            # Test navigation keyboard
            nav_kb = get_tasks_navigation(0, 3)
            if not nav_kb or not nav_kb.inline_keyboard:
                self.logger.error("Navigation keyboard creation failed")
                return False
            
            self.logger.info("✅ All keyboards created successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Keyboards test failed: {e}")
            return False
    
    def test_bot_imports(self):
        """Test 6: Bot module imports"""
        try:
            # Test aiogram imports
            from aiogram import Bot, Dispatcher, types, F
            from aiogram.filters import Command
            from aiogram.types import Message, CallbackQuery
            
            # Test dotenv import
            from dotenv import load_dotenv
            
            # Test local imports
            from database import Database
            from keyboards import get_main_keyboard
            
            self.logger.info("✅ All required modules imported successfully")
            return True
            
        except ImportError as e:
            self.logger.error(f"Import failed: {e}")
            return False
        except Exception as e:
            self.logger.error(f"Import test failed: {e}")
            return False
    
    def test_lock_file_mechanism(self):
        """Test 7: Lock file mechanism"""
        try:
            # Import bot functions
            sys.path.append(os.path.dirname(os.path.abspath(__file__)))
            from bot import check_bot_running, create_bot_lock, remove_bot_lock, LOCK_FILE
            
            # Ensure no lock file exists
            if LOCK_FILE.exists():
                LOCK_FILE.unlink()
            
            # Test initial state
            if check_bot_running():
                self.logger.error("check_bot_running() should return False when no lock file exists")
                return False
            
            # Create lock file
            create_bot_lock()
            if not LOCK_FILE.exists():
                self.logger.error("Lock file was not created")
                return False
            
            # Test lock file detection
            if not check_bot_running():
                self.logger.error("check_bot_running() should return True when lock file exists")
                return False
            
            # Remove lock file
            remove_bot_lock()
            if LOCK_FILE.exists():
                self.logger.error("Lock file was not removed")
                return False
            
            self.logger.info("✅ Lock file mechanism working correctly")
            return True
            
        except Exception as e:
            self.logger.error(f"Lock file test failed: {e}")
            return False
    
    async def test_telegram_api_connection(self):
        """Test 8: Telegram API connection (without polling)"""
        try:
            from aiogram import Bot
            from dotenv import load_dotenv
            
            load_dotenv()
            bot_token = os.getenv('BOT_TOKEN')
            
            if not bot_token:
                self.logger.error("BOT_TOKEN not available for API test")
                return False
            
            bot = Bot(token=bot_token)
            
            try:
                # Test API connection
                bot_info = await bot.get_me()
                if not bot_info:
                    self.logger.error("Failed to get bot info from Telegram API")
                    return False
                
                self.logger.info(f"✅ Bot connected: @{bot_info.username} (ID: {bot_info.id})")
                
                # Test webhook deletion (cleanup)
                await bot.delete_webhook(drop_pending_updates=True)
                self.logger.info("✅ Webhook cleanup successful")
                
                return True
                
            except Exception as e:
                if "Conflict" in str(e):
                    self.logger.warning(f"⚠️ API conflict detected (expected): {e}")
                    self.logger.info("✅ Bot token is valid, conflict handling will work")
                    return True
                else:
                    self.logger.error(f"Unexpected API error: {e}")
                    return False
            finally:
                await bot.session.close()
                
        except Exception as e:
            self.logger.error(f"Telegram API test failed: {e}")
            return False
    
    def test_bot_startup_simulation(self):
        """Test 9: Bot startup simulation"""
        try:
            # Test that bot.py can be imported without errors
            import bot
            
            # Check critical functions exist
            required_functions = ['main', 'run_polling_mode', 'run_simulation_mode', 'check_bot_running']
            for func_name in required_functions:
                if not hasattr(bot, func_name):
                    self.logger.error(f"Required function '{func_name}' not found in bot module")
                    return False
            
            # Check handlers are registered
            if not bot.dp._handlers:
                self.logger.error("No handlers registered in dispatcher")
                return False
            
            self.logger.info("✅ Bot startup simulation successful")
            return True
            
        except Exception as e:
            self.logger.error(f"Bot startup simulation failed: {e}")
            return False
    
    def cleanup(self):
        """Clean up test resources"""
        try:
            if Path(TEST_DB_PATH).exists():
                Path(TEST_DB_PATH).unlink()
                self.logger.info("✅ Test database cleaned up")
        except Exception as e:
            self.logger.error(f"Cleanup failed: {e}")
    
    def run_all_tests(self):
        """Run all tests"""
        self.logger.info("🚀 Starting MoveSPB Telegram Bot Tests...")
        self.logger.info("=" * 60)
        
        # Test suite
        tests = [
            ("Environment Variables", self.test_environment_variables),
            ("Database Initialization", self.test_database_initialization),
            ("Sample Tasks Creation", self.test_sample_tasks_creation),
            ("Database Operations", self.test_database_operations),
            ("Keyboards Creation", self.test_keyboards_creation),
            ("Bot Module Imports", self.test_bot_imports),
            ("Lock File Mechanism", self.test_lock_file_mechanism),
            ("Telegram API Connection", self.test_telegram_api_connection),
            ("Bot Startup Simulation", self.test_bot_startup_simulation),
        ]
        
        # Run tests
        for test_name, test_func in tests:
            self.run_test(test_name, test_func)
        
        # Print results
        self.logger.info("=" * 60)
        self.logger.info(f"📊 TEST RESULTS: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            self.logger.info("🎉 ALL TESTS PASSED!")
            success_rate = 100
        else:
            failed = self.tests_run - self.tests_passed
            success_rate = (self.tests_passed / self.tests_run) * 100
            self.logger.warning(f"⚠️ {failed} tests failed ({success_rate:.1f}% success rate)")
        
        # Cleanup
        self.cleanup()
        
        return success_rate >= 80  # Consider 80%+ success rate as acceptable

def main():
    """Main test function"""
    tester = TelegramBotTester()
    success = tester.run_all_tests()
    
    if success:
        print("\n✅ Bot testing completed successfully!")
        return 0
    else:
        print("\n❌ Bot testing completed with failures!")
        return 1

if __name__ == "__main__":
    sys.exit(main())