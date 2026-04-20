"""
Модуль управления базой данных SQLite
Создает таблицы, выполняет операции чтения/записи пользовательских настроек
"""
import sqlite3
import json
import logging
from typing import Dict, Any, Optional
from config import DATABASE_PATH

logger = logging.getLogger(__name__)

class DatabaseManager:
    """
    Класс для управления базой данных пользователей
    """
    
    def __init__(self, db_path: str = DATABASE_PATH):
        """
        Инициализация менеджера базы данных
        
        Args:
            db_path: путь к файлу базы данных
        """
        self.db_path = db_path
        self.init_database()  # Создаем таблицы при инициализации
    
    def init_database(self) -> None:
        """
        Создание таблицы пользовательских настроек при первом запуске
        """
        try:
            # Подключаемся к базе данных
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Создаем таблицу user_settings если она не существует
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS user_settings (
                        user_id INTEGER PRIMARY KEY,                    -- Уникальный ID пользователя
                        dietary_restrictions TEXT DEFAULT '{}',         -- Диетические ограничения в JSON
                        cooking_level TEXT DEFAULT 'intermediate',      -- Уровень кулинарии
                        goals TEXT DEFAULT '[]',                        -- Цели питания
                        equipment TEXT DEFAULT '[]',                    -- Оборудование на кухне
                        meal_preferences TEXT DEFAULT '[]',             -- Вкусовые предпочтения
                        excluded_products TEXT DEFAULT '[]',            -- Исключенные продукты
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, -- Дата создания записи
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP  -- Дата последнего обновления
                    )
                ''')
                
                # Создаем индекс для быстрого поиска по user_id
                cursor.execute('''
                    CREATE INDEX IF NOT EXISTS idx_user_id 
                    ON user_settings (user_id)
                ''')
                
                conn.commit()
                logger.info("База данных успешно инициализирована")
                
        except sqlite3.Error as e:
            logger.error(f"Ошибка инициализации базы данных: {e}")
            raise
    
    def get_user_settings(self, user_id: int) -> Dict[str, Any]:
        """
        Получение настроек пользователя
        
        Args:
            user_id: ID пользователя
            
        Returns:
            Словарь с настройками пользователя
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Выполняем запрос на получение настроек пользователя
                cursor.execute('''
                    SELECT dietary_restrictions, cooking_level, goals, 
                           equipment, meal_preferences, excluded_products
                    FROM user_settings 
                    WHERE user_id = ?
                ''', (user_id,))
                
                result = cursor.fetchone()
                
                if result:
                    # Распаковываем полученные данные
                    dietary_restrictions, cooking_level, goals, \
                    equipment, meal_preferences, excluded_products = result
                    
                    # Преобразуем JSON-строки обратно в Python-объекты
                    return {
                        'dietary_restrictions': json.loads(dietary_restrictions),
                        'cooking_level': cooking_level,
                        'goals': json.loads(goals),
                        'equipment': json.loads(equipment),
                        'meal_preferences': json.loads(meal_preferences),
                        'excluded_products': json.loads(excluded_products)
                    }
                else:
                    # Если пользователя нет в базе, возвращаем настройки по умолчанию
                    return self.get_default_settings()
                    
        except sqlite3.Error as e:
            logger.error(f"Ошибка получения настроек пользователя {user_id}: {e}")
            return self.get_default_settings()
    
    def update_user_settings(self, user_id: int, settings: Dict[str, Any]) -> bool:
        """
        Обновление настроек пользователя
        
        Args:
            user_id: ID пользователя
            settings: словарь с новыми настройками
            
        Returns:
            True если обновление прошло успешно, False в случае ошибки
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Преобразуем Python-объекты в JSON-строки для сохранения
                cursor.execute('''
                    INSERT OR REPLACE INTO user_settings 
                    (user_id, dietary_restrictions, cooking_level, goals, 
                     equipment, meal_preferences, excluded_products, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ''', (
                    user_id,
                    json.dumps(settings.get('dietary_restrictions', {})),
                    settings.get('cooking_level', 'intermediate'),
                    json.dumps(settings.get('goals', [])),
                    json.dumps(settings.get('equipment', [])),
                    json.dumps(settings.get('meal_preferences', [])),
                    json.dumps(settings.get('excluded_products', []))
                ))
                
                conn.commit()
                logger.info(f"Настройки пользователя {user_id} успешно обновлены")
                return True
                
        except sqlite3.Error as e:
            logger.error(f"Ошибка обновления настроек пользователя {user_id}: {e}")
            return False
    
    def get_default_settings(self) -> Dict[str, Any]:
        """
        Получение настроек по умолчанию
        
        Returns:
            Словарь с настройками по умолчанию
        """
        return {
            'dietary_restrictions': {
                'allergies': [],      # Аллергии
                'dislikes': [],       # Нелюбимые продукты
                'religious': [],      # Религиозные ограничения
                'health': []          # Ограничения по здоровью
            },
            'cooking_level': 'intermediate',  # Уровень кулинарии: beginner, intermediate, expert
            'goals': [],                      # Цели: weight_loss, muscle_gain, maintenance
            'equipment': [],                  # Оборудование: oven, blender, air_fryer
            'meal_preferences': [],           # Предпочтения: spicy, comfort_food, quick
            'excluded_products': []           # Исключенные продукты
        }
    
    def reset_user_settings(self, user_id: int) -> bool:
        """
        Сброс настроек пользователя к значениям по умолчанию
        
        Args:
            user_id: ID пользователя
            
        Returns:
            True если сброс прошел успешно, False в случае ошибки
        """
        default_settings = self.get_default_settings()
        return self.update_user_settings(user_id, default_settings)
    
    def add_recipe_to_history(self, user_id: int, recipe_hash: str, 
                             recipe_content: str, recipe_title: str = None,
                             recipe_type: str = 'recipe', category: str = None,
                             ingredients_summary: list = None, cooking_time: str = None,
                             difficulty: str = None) -> bool:
        """
        Добавление рецепта в историю показов
        
        Args:
            user_id: ID пользователя
            recipe_hash: хэш рецепта
            recipe_content: полный текст рецепта
            recipe_title: название рецепта
            recipe_type: тип (recipe или daily_ration)
            category: категория рецепта
            ingredients_summary: краткий список ингредиентов
            cooking_time: время приготовления
            difficulty: сложность
            
        Returns:
            True если успешно добавлено
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Создаем таблицу recipe_history если не существует
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS recipe_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER NOT NULL,
                        recipe_hash TEXT NOT NULL,
                        recipe_content TEXT,
                        recipe_title TEXT,
                        recipe_type TEXT DEFAULT 'recipe',
                        category TEXT,
                        ingredients_summary TEXT DEFAULT '[]',
                        cooking_time TEXT,
                        difficulty TEXT,
                        shown_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                cursor.execute('''
                    CREATE INDEX IF NOT EXISTS idx_recipe_user 
                    ON recipe_history (user_id, shown_at)
                ''')
                
                # Вставляем запись
                cursor.execute('''
                    INSERT INTO recipe_history 
                    (user_id, recipe_hash, recipe_content, recipe_title, 
                     recipe_type, category, ingredients_summary, cooking_time, difficulty)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    user_id, recipe_hash, recipe_content[:10000] if recipe_content else None,
                    recipe_title, recipe_type, category,
                    json.dumps(ingredients_summary or []), cooking_time, difficulty
                ))
                
                conn.commit()
                logger.info(f"Рецепт добавлен в историю для пользователя {user_id}")
                return True
                
        except sqlite3.Error as e:
            logger.error(f"Ошибка добавления рецепта в историю: {e}")
            return False
    
    def get_recipe_titles_for_period(self, user_id: int, days: int = 30) -> list:
        """
        Получение названий рецептов за период
        
        Args:
            user_id: ID пользователя
            days: количество дней
            
        Returns:
            Список названий рецептов
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT DISTINCT recipe_title FROM recipe_history
                    WHERE user_id = ? AND shown_at >= datetime('now', '-' || ? || ' days')
                    ORDER BY shown_at DESC
                    LIMIT 20
                ''', (user_id, days))
                
                results = cursor.fetchall()
                return [row[0] for row in results if row[0]]
                
        except sqlite3.Error as e:
            logger.error(f"Ошибка получения истории рецептов: {e}")
            return []
    
    def get_recent_recipe_history(self, user_id: int, days: int = 30, limit: int = 20) -> list:
        """
        Получение полной истории рецептов за период
        
        Args:
            user_id: ID пользователя
            days: количество дней
            limit: максимальное количество записей
            
        Returns:
            Список словарей с информацией о рецептах
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT recipe_hash, recipe_content, recipe_title, 
                           recipe_type, category, ingredients_summary,
                           cooking_time, difficulty, shown_at
                    FROM recipe_history
                    WHERE user_id = ? AND shown_at >= datetime('now', '-' || ? || ' days')
                    ORDER BY shown_at DESC
                    LIMIT ?
                ''', (user_id, days, limit))
                
                results = cursor.fetchall()
                return [
                    {
                        'recipe_hash': row[0],
                        'recipe_content': row[1],
                        'recipe_title': row[2],
                        'recipe_type': row[3],
                        'category': row[4],
                        'ingredients_summary': json.loads(row[5]) if row[5] else [],
                        'cooking_time': row[6],
                        'difficulty': row[7],
                        'shown_at': row[8]
                    }
                    for row in results
                ]
                
        except sqlite3.Error as e:
            logger.error(f"Ошибка получения истории рецептов: {e}")
            return []
    
    def add_conversation_message(self, user_id: int, message_type: str, 
                                message_text: str, context_recipe_id: int = None,
                                parent_message_id: int = None) -> int:
        """
        Добавление сообщения диалога в историю
        
        Args:
            user_id: ID пользователя
            message_type: тип сообщения (user_query или bot_response)
            message_text: текст сообщения
            context_recipe_id: ID контекстного рецепта
            parent_message_id: ID родительского сообщения (для ответов)
            
        Returns:
            ID добавленного сообщения или None при ошибке
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Создаем таблицу conversation_history если не существует
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS conversation_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER NOT NULL,
                        message_type TEXT NOT NULL,
                        message_text TEXT,
                        context_recipe_id INTEGER,
                        parent_message_id INTEGER,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                cursor.execute('''
                    CREATE INDEX IF NOT EXISTS idx_conversation_user 
                    ON conversation_history (user_id, created_at)
                ''')
                
                cursor.execute('''
                    INSERT INTO conversation_history 
                    (user_id, message_type, message_text, context_recipe_id, parent_message_id)
                    VALUES (?, ?, ?, ?, ?)
                ''', (user_id, message_type, message_text[:5000] if message_text else None, 
                      context_recipe_id, parent_message_id))
                
                conn.commit()
                return cursor.lastrowid
                
        except sqlite3.Error as e:
            logger.error(f"Ошибка добавления сообщения диалога: {e}")
            return None
    
    def get_recent_conversation(self, user_id: int, limit: int = 10, 
                               minutes: int = 60) -> list:
        """
        Получение последних сообщений диалога
        
        Args:
            user_id: ID пользователя
            limit: максимальное количество сообщений
            minutes: за сколько минут брать историю
            
        Returns:
            Список сообщений
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, message_type, message_text, created_at
                    FROM conversation_history
                    WHERE user_id = ? AND created_at >= datetime('now', '-' || ? || ' minutes')
                    ORDER BY created_at DESC
                    LIMIT ?
                ''', (user_id, minutes, limit * 2))  # Берем больше, т.к. фильтруем пары
                
                results = cursor.fetchall()
                return [
                    {
                        'id': row[0],
                        'message_type': row[1],
                        'message_text': row[2],
                        'created_at': row[3]
                    }
                    for row in reversed(results)  # Возвращаем в хронологическом порядке
                ]
                
        except sqlite3.Error as e:
            logger.error(f"Ошибка получения истории диалога: {e}")
            return []

# Глобальный экземпляр менеджера базы данных
db_manager = DatabaseManager()