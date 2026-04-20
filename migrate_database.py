#!/usr/bin/env python3
"""
Скрипт миграции базы данных для добавления таблиц памяти
Запускается автоматически при первом запуске бота после обновления
"""
import sqlite3
import logging
import sys

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def migrate_database(db_path: str = 'users.db'):
    """
    Миграция базы данных для добавления таблиц памяти
    
    Args:
        db_path: путь к файлу базы данных
    """
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        logger.info("Начинаю миграцию базы данных...")
        
        # 1. Создаем таблицу истории рецептов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS recipe_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                recipe_hash TEXT NOT NULL,
                recipe_title TEXT,
                recipe_content TEXT NOT NULL,
                recipe_type TEXT DEFAULT 'recipe',
                category TEXT,
                ingredients_summary TEXT,
                cooking_time TEXT,
                difficulty TEXT,
                shown_count INTEGER DEFAULT 1,
                user_feedback INTEGER DEFAULT 0,
                feedback_comment TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_shown_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES user_settings(user_id) ON DELETE CASCADE
            )
        ''')
        logger.info("Таблица recipe_history создана/проверена")
        
        # 2. Создаем индексы для recipe_history
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_history_user 
            ON recipe_history (user_id)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_history_hash 
            ON recipe_history (recipe_hash)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_history_date 
            ON recipe_history (last_shown_at)
        ''')
        logger.info("Индексы для recipe_history созданы/проверены")
        
        # 3. Создаем таблицу истории диалогов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS conversation_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                message_type TEXT NOT NULL,
                message_text TEXT NOT NULL,
                context_recipe_id INTEGER,
                parent_message_id INTEGER,
                metadata TEXT DEFAULT '{}',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES user_settings(user_id) ON DELETE CASCADE,
                FOREIGN KEY (context_recipe_id) REFERENCES recipe_history(id) ON DELETE SET NULL
            )
        ''')
        logger.info("Таблица conversation_history создана/проверена")
        
        # 4. Создаем индексы для conversation_history
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_conversation_user 
            ON conversation_history (user_id)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_conversation_parent 
            ON conversation_history (parent_message_id)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_conversation_context 
            ON conversation_history (context_recipe_id)
        ''')
        logger.info("Индексы для conversation_history созданы/проверены")
        
        # 5. Проверяем существующие данные (опционально)
        cursor.execute("SELECT COUNT(*) FROM user_settings")
        user_count = cursor.fetchone()[0]
        logger.info(f"В базе данных {user_count} пользователей")
        
        conn.commit()
        conn.close()
        
        logger.info("✅ Миграция базы данных успешно завершена!")
        return True
        
    except sqlite3.Error as e:
        logger.error(f"❌ Ошибка миграции базы данных: {e}")
        return False
    except Exception as e:
        logger.error(f"❌ Неизвестная ошибка при миграции: {e}")
        return False

if __name__ == "__main__":
    if len(sys.argv) > 1:
        db_path = sys.argv[1]
    else:
        db_path = 'users.db'
    
    success = migrate_database(db_path)
    
    if success:
        print("\n✅ Миграция завершена успешно!")
        print(f"База данных '{db_path}' обновлена с поддержкой памяти.")
        print("\nТеперь можно запускать бота с новыми функциями:")
        print("  python main.py")
        sys.exit(0)
    else:
        print("\n❌ Миграция не удалась!")
        print("Проверьте права доступа к файлу базы данных.")
        sys.exit(1)