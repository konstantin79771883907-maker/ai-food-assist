import logging
from typing import Dict, Any, List
from database import db_manager
from config import MAX_EXCLUSIONS, MAX_EQUIPMENT_ITEMS

logger = logging.getLogger(__name__)

class UserManager:
    def __init__(self):
        self.user_states = {}
        self.user_temp_data = {}
    
    def get_user_settings(self, user_id: int) -> Dict[str, Any]:
        return db_manager.get_user_settings(user_id)
    
    def update_user_settings(self, user_id: int, settings: Dict[str, Any]) -> bool:
        return db_manager.update_user_settings(user_id, settings)
    
    def reset_user_settings(self, user_id: int) -> bool:
        return db_manager.reset_user_settings(user_id)
    
    def add_exclusion(self, user_id: int, exclusion_type: str, items: List[str]) -> bool:
        try:
            settings = self.get_user_settings(user_id)
            
            current_exclusions = settings['dietary_restrictions'].get(exclusion_type, [])
            new_exclusions = current_exclusions + items
            
            if len(new_exclusions) > MAX_EXCLUSIONS:
                logger.warning(f"Пользователь {user_id} превысил лимит исключений: {len(new_exclusions)}")
                return False
            
            new_exclusions = list(set(new_exclusions))
            
            settings['dietary_restrictions'][exclusion_type] = new_exclusions
            
            excluded_products = settings.get('excluded_products', [])
            excluded_products.extend(items)
            settings['excluded_products'] = list(set(excluded_products))
            
            return self.update_user_settings(user_id, settings)
            
        except Exception as e:
            logger.error(f"Ошибка добавления исключения для пользователя {user_id}: {e}")
            return False
    
    def remove_exclusion(self, user_id: int, exclusion_type: str, items: List[str]) -> bool:
        try:
            settings = self.get_user_settings(user_id)
            
            current_exclusions = settings['dietary_restrictions'].get(exclusion_type, [])
            updated_exclusions = [item for item in current_exclusions if item not in items]
            
            settings['dietary_restrictions'][exclusion_type] = updated_exclusions
            
            excluded_products = settings.get('excluded_products', [])
            updated_excluded = [item for item in excluded_products if item not in items]
            settings['excluded_products'] = updated_excluded
            
            return self.update_user_settings(user_id, settings)
            
        except Exception as e:
            logger.error(f"Ошибка удаления исключения для пользователя {user_id}: {e}")
            return False
    
    def add_equipment(self, user_id: int, equipment: List[str]) -> bool:
        try:
            settings = self.get_user_settings(user_id)
            
            current_equipment = settings.get('equipment', [])
            new_equipment = current_equipment + equipment
            
            if len(new_equipment) > MAX_EQUIPMENT_ITEMS:
                logger.warning(f"Пользователь {user_id} превысил лимит оборудования: {len(new_equipment)}")
                return False
            
            new_equipment = list(set(new_equipment))
            
            settings['equipment'] = new_equipment
            
            return self.update_user_settings(user_id, settings)
            
        except Exception as e:
            logger.error(f"Ошибка добавления оборудования для пользователя {user_id}: {e}")
            return False
    
    def remove_equipment(self, user_id: int, equipment: List[str]) -> bool:
        try:
            settings = self.get_user_settings(user_id)
            
            current_equipment = settings.get('equipment', [])
            updated_equipment = [item for item in current_equipment if item not in equipment]
            
            settings['equipment'] = updated_equipment
            
            return self.update_user_settings(user_id, settings)
            
        except Exception as e:
            logger.error(f"Ошибка удаления оборудования для пользователя {user_id}: {e}")
            return False
    
    def set_cooking_level(self, user_id: int, level: str) -> bool:
        try:
            settings = self.get_user_settings(user_id)
            settings['cooking_level'] = level
            return self.update_user_settings(user_id, settings)
        except Exception as e:
            logger.error(f"Ошибка установки уровня кулинарии для пользователя {user_id}: {e}")
            return False
    
    def toggle_goal(self, user_id: int, goal: str) -> bool:
        try:
            settings = self.get_user_settings(user_id)
            
            goals = settings.get('goals', [])
            if goal in goals:
                goals.remove(goal)
            else:
                goals.append(goal)
            
            settings['goals'] = list(set(goals))
            return self.update_user_settings(user_id, settings)
        except Exception as e:
            logger.error(f"Ошибка переключения цели для пользователя {user_id}: {e}")
            return False
    
    def set_user_state(self, user_id: int, state: str) -> None:
        self.user_states[user_id] = state
    
    def get_user_state(self, user_id: int) -> str:
        return self.user_states.get(user_id, 'main_menu')
    
    def clear_user_state(self, user_id: int) -> None:
        if user_id in self.user_states:
            del self.user_states[user_id]
    
    def set_temp_data(self, user_id: int, key: str, value: Any) -> None:
        if user_id not in self.user_temp_data:
            self.user_temp_data[user_id] = {}
        self.user_temp_data[user_id][key] = value
    
    def get_temp_data(self, user_id: int, key: str, default: Any = None) -> Any:
        user_data = self.user_temp_data.get(user_id, {})
        return user_data.get(key, default)
    
    def clear_temp_data(self, user_id: int, key: str = None) -> None:
        if user_id in self.user_temp_data:
            if key is None:
                del self.user_temp_data[user_id]
            elif key in self.user_temp_data[user_id]:
                del self.user_temp_data[user_id][key]

user_manager = UserManager()