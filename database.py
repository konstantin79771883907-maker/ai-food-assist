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

# Глобальный экземпляр менеджера базы данных
db_manager = DatabaseManager()