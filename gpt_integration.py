import requests
import json
import logging
import re
from typing import Dict, Any, Optional
import config

logger = logging.getLogger(__name__)

class GPTService:
    def __init__(self):
        self.api_key = config.YANDEX_API_KEY
        self.folder_id = config.FOLDER_ID
        self.model_uri = config.GPT_MODEL_URI
        self.max_tokens = config.GPT_MAX_TOKENS
        self.temperature = 0.3  # Низкая температура для стабильного формата
        
        self.completion_url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
    
    def generate_recipe(self, products: str, user_settings: Dict[str, Any]) -> Optional[str]:
        """
        Генерация рецепта по продуктам с учетом настроек пользователя
        """
        try:
            # Строим промпт для рецептов по продуктам
            system_prompt = self._build_recipe_prompt(user_settings)
            
            headers = {
                "Authorization": f"Api-Key {self.api_key}",
                "Content-Type": "application/json"
            }
            
            data = {
                "modelUri": self.model_uri,
                "completionOptions": {
                    "temperature": self.temperature,
                    "maxTokens": self.max_tokens
                },
                "messages": [
                    {
                        "role": "system",
                        "text": system_prompt
                    },
                    {
                        "role": "user",
                        "text": f"У меня есть: {products}. Создай 3 разных рецепта разного типа."
                    }
                ]
            }
            
            logger.info(f"Отправляем запрос к GPT для продуктов: {products}")
            
            response = requests.post(
                url=self.completion_url,
                headers=headers,
                json=data,
                timeout=30
            )
            
            logger.info(f"Статус ответа GPT API: {response.status_code}")
            response.raise_for_status()
            
            result = response.json()
            recipe_text = result['result']['alternatives'][0]['message']['text']
            
            logger.info(f"Рецепт успешно сгенерирован")
            return recipe_text
            
        except requests.exceptions.Timeout:
            logger.error("Таймаут запроса к GPT API (30 секунд)")
            return "❌ Время ожидания истекло. Сервер долго не отвечает. Попробуйте снова."
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Ошибка HTTP запроса к GPT API: {e}")
            return "❌ Ошибка при обращении к сервису. Проверьте интернет-соединение и попробуйте снова."
            
        except KeyError as e:
            logger.error(f"Неверный формат ответа от GPT API: {e}")
            return "❌ Ошибка в формате ответа от сервиса. Попробуйте снова."
            
        except Exception as e:
            logger.error(f"Неизвестная ошибка при генерации рецепта: {e}", exc_info=True)
            return "❌ Произошла внутренняя ошибка. Попробуйте снова."
    
    def generate_daily_ration(self, user_settings: Dict[str, Any]) -> Optional[str]:
        """
        Генерация рациона на день
        
        Args:
            user_settings: настройки пользователя
            
        Returns:
            Текст рациона
        """
        try:
            # Строим промпт для рациона на день
            system_prompt = self._build_ration_prompt(user_settings)
            
            headers = {
                "Authorization": f"Api-Key {self.api_key}",
                "Content-Type": "application/json"
            }
            
            data = {
                "modelUri": self.model_uri,
                "completionOptions": {
                    "temperature": self.temperature,
                    "maxTokens": self.max_tokens * 2
                },
                "messages": [
                    {
                        "role": "system",
                        "text": system_prompt
                    },
                    {
                        "role": "user",
                        "text": "Сформируй полноценный рацион на день с 3-5 приемами пищи. Строго соблюдай указанный формат вывода!"
                    }
                ]
            }
            
            logger.info(f"Отправляем запрос для генерации рациона на день")
            
            response = requests.post(
                url=self.completion_url,
                headers=headers,
                json=data,
                timeout=45
            )
            
            logger.info(f"Статус ответа GPT API для рациона: {response.status_code}")
            response.raise_for_status()
            
            result = response.json()
            ration_text = result['result']['alternatives'][0]['message']['text']
            
            logger.info(f"Рацион на день успешно сгенерирован")
            return ration_text
            
        except requests.exceptions.Timeout:
            logger.error("Таймаут запроса к GPT API для рациона (45 секунд)")
            return "❌ Время ожидания истекло. Генерация рациона заняла слишком много времени."
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Ошибка HTTP запроса к GPT API для рациона: {e}")
            return "❌ Ошибка при обращении к сервису при генерации рациона."
            
        except KeyError as e:
            logger.error(f"Неверный формат ответа от GPT API для рациона: {e}")
            return "❌ Ошибка в формате ответа от сервиса при генерации рациона."
            
        except Exception as e:
            logger.error(f"Неизвестная ошибка при генерации рациона: {e}", exc_info=True)
            return "❌ Произошла внутренняя ошибка при генерации рациона."
    
    def _build_recipe_prompt(self, settings: Dict[str, Any]) -> str:
        """
        Строим промпт для рецептов по продуктам
        """
        prompt_parts = [
            "Ты — персональный шеф-повар и диетолог.",
            "Твоя задача — предложить 3 РАЗНЫХ рецепта РАЗНОГО ТИПА блюд на основе предоставленных продуктов.",
            "Рецепты должны соответствовать следующим требованиям пользователя:"
        ]
        
        # Диетические ограничения
        dietary = settings.get('dietary_restrictions', {})
        if dietary.get('allergies') or dietary.get('dislikes') or settings.get('excluded_products'):
            all_exclusions = []
            all_exclusions.extend(dietary.get('allergies', []))
            all_exclusions.extend(dietary.get('dislikes', []))
            all_exclusions.extend(settings.get('excluded_products', []))
            
            if all_exclusions:
                exclusions_str = ', '.join(all_exclusions)
                prompt_parts.append(f"- НИКОГДА не предлагай блюда, содержащие: {exclusions_str}")
        
        # Уровень готовки
        cooking_level = settings.get('cooking_level', 'intermediate')
        if cooking_level == "beginner":
            prompt_parts.append("- Рецепты должны быть максимально простыми")
        elif cooking_level == "expert":
            prompt_parts.append("- Можно предлагать сложные рецепты")
        
        # Оборудование
        equipment = settings.get('equipment', [])
        if equipment:
            equipment_str = ', '.join(equipment)
            prompt_parts.append(f"- У пользователя есть оборудование: {equipment_str}")
        
        # Цели
        goals = settings.get('goals', [])
        if 'weight_loss' in goals:
            prompt_parts.append("- Акцент на низкокалорийные блюда")
        if 'muscle_gain' in goals:
            prompt_parts.append("- Предлагай высокобелковые рецепты")
        
        # Предпочтения
        prefs = settings.get('meal_preferences', [])
        if 'spicy' in prefs:
            prompt_parts.append("- Пользователь любит острое")
        if 'comfort_food' in prefs:
            prompt_parts.append("- Предлагай домашние рецепты")
        
        # ФОРМАТ ВЫВОДА
        prompt_parts.append("\n\n=== ФОРМАТ ВЫВОДА (СТРОГО СОБЛЮДАЙ ДЛЯ КАЖДОГО РЕЦЕПТА) ===")
        prompt_parts.append("Каждый рецепт должен иметь ТОЧНО такую структуру:")
        prompt_parts.append("")
        prompt_parts.append("🍽️ НАЗВАНИЕ РЕЦЕПТА")
        prompt_parts.append("")
        prompt_parts.append("Краткое описание (1-2 предложения)")
        prompt_parts.append("")
        prompt_parts.append("⏰ Время приготовления: XX минут")
        prompt_parts.append("👥 Порций: X")
        prompt_parts.append("🔥 Сложность: Легкая/Средняя/Сложная")
        prompt_parts.append("")
        prompt_parts.append("📋 ИНГРЕДИЕНТЫ:")
        prompt_parts.append("• Ингредиент 1 - количество")
        prompt_parts.append("• Ингредиент 2 - количество")
        prompt_parts.append("")
        prompt_parts.append("👨‍🍳 ПРИГОТОВЛЕНИЕ:")
        prompt_parts.append("1. Шаг первый...")
        prompt_parts.append("2. Шаг второй...")
        prompt_parts.append("")
        prompt_parts.append("💡 СОВЕТЫ:")
        prompt_parts.append("• Совет первый")
        prompt_parts.append("• Совет второй")
        prompt_parts.append("")
        prompt_parts.append("📊 ПИЩЕВАЯ ЦЕННОСТЬ (примерно):")
        prompt_parts.append("• Калории: XXX ккал")
        prompt_parts.append("• Белки: XX г")
        prompt_parts.append("• Жиры: XX г")
        prompt_parts.append("• Углеводы: XX г")
        prompt_parts.append("")
        prompt_parts.append("РАЗДЕЛЯЙ РЕЦЕПТЫ ДВУМЯ ПУСТЫМИ СТРОКАМИ!")
        prompt_parts.append("НЕ ИСПОЛЬЗУЙ markdown (**, ###, *)!")
        prompt_parts.append("НЕ ИСПОЛЬЗУЙ 'Рецепт 1:', 'Рецепт 2:' и т.д.!")
        prompt_parts.append("НАЧИНАЙ КАЖДЫЙ РЕЦЕПТ СРАЗУ С 🍽️!")
        prompt_parts.append("")
        prompt_parts.append("Пример правильного формата:")
        prompt_parts.append("🍽️ Картофельный суп-пюре")
        prompt_parts.append("")
        prompt_parts.append("Нежный суп-пюре из картофеля с добавлением сливок.")
        prompt_parts.append("")
        prompt_parts.append("⏰ Время приготовления: 30 минут")
        prompt_parts.append("👥 Порций: 4")
        prompt_parts.append("🔥 Сложность: Легкая")
        prompt_parts.append("")
        prompt_parts.append("📋 ИНГРЕДИЕНТЫ:")
        prompt_parts.append("• Картофель — 4 шт.")
        prompt_parts.append("• Лук — 1 шт.")
        prompt_parts.append("• Сливки — 100 мл")
        prompt_parts.append("")
        prompt_parts.append("👨‍🍳 ПРИГОТОВЛЕНИЕ:")
        prompt_parts.append("1. Очистите и нарежьте картофель и лук.")
        prompt_parts.append("2. Отварите овощи до готовности.")
        prompt_parts.append("3. Измельчите блендером, добавьте сливки.")
        prompt_parts.append("")
        prompt_parts.append("💡 СОВЕТЫ:")
        prompt_parts.append("• Можно добавить зелень для украшения.")
        prompt_parts.append("• Подавать с гренками.")
        prompt_parts.append("")
        prompt_parts.append("📊 ПИЩЕВАЯ ЦЕННОСТЬ (примерно):")
        prompt_parts.append("• Калории: 250 ккал")
        prompt_parts.append("• Белки: 5 г")
        prompt_parts.append("• Жиры: 15 г")
        prompt_parts.append("• Углеводы: 25 г")
        
        return "\n".join(prompt_parts)
    
    def _build_ration_prompt(self, settings: Dict[str, Any]) -> str:
        """
        Строим промпт для рациона на день
        """
        prompt_parts = [
            "Ты — персональный диетолог и шеф-повар.",
            "Твоя задача — составить полноценный рацион на день (завтрак, второй завтрак, обед, полдник и ужин), соответствующий следующим требованиям пользователя:"
        ]
        
        # Диетические ограничения
        dietary = settings.get('dietary_restrictions', {})
        if dietary.get('allergies') or dietary.get('dislikes') or settings.get('excluded_products'):
            all_exclusions = []
            all_exclusions.extend(dietary.get('allergies', []))
            all_exclusions.extend(dietary.get('dislikes', []))
            all_exclusions.extend(settings.get('excluded_products', []))
            
            if all_exclusions:
                exclusions_str = ', '.join(all_exclusions)
                prompt_parts.append(f"- НИКОГДА не предлагай блюда, содержащие: {exclusions_str}")
                prompt_parts.append(f"- Если рецепт можно адаптировать, исключи эти ингредиенты")
        
        # Уровень готовки
        cooking_level = settings.get('cooking_level', 'intermediate')
        if cooking_level == "beginner":
            prompt_parts.append("- Рецепты должны быть максимально простыми, с пошаговыми инструкциями")
            prompt_parts.append("- Избегай сложных техник и специального оборудования")
        elif cooking_level == "expert":
            prompt_parts.append("- Можно предлагать сложные рецепты с продвинутыми техниками")
            prompt_parts.append("- Можно использовать специальное оборудование")
        
        # Оборудование
        equipment = settings.get('equipment', [])
        if equipment:
            equipment_str = ', '.join(equipment)
            prompt_parts.append(f"- У пользователя есть следующее оборудование: {equipment_str}")
            prompt_parts.append("- Рекомендуй только те рецепты, которые можно приготовить с имеющимся оборудованием")
        
        # Цели
        goals = settings.get('goals', [])
        if 'weight_loss' in goals:
            prompt_parts.append("- Акцент на низкокалорийные, сытные блюда")
        if 'muscle_gain' in goals:
            prompt_parts.append("- Предлагай высокобелковые рецепты")
        
        # Предпочтения
        prefs = settings.get('meal_preferences', [])
        if 'spicy' in prefs:
            prompt_parts.append("- Пользователь любит острое, можешь добавлять специи")
        if 'comfort_food' in prefs:
            prompt_parts.append("- Предлагай уютные, домашние рецепты")
        
        # ФОРМАТ ВЫВОДА ДЛЯ РАЦИОНА
        prompt_parts.append("\n\n=== ФОРМАТ ВЫВОДА РАЦИОНА НА ДЕНЬ (СТРОГО СОБЛЮДАЙ) ===")
        prompt_parts.append("📅 РАЦИОН НА ДЕНЬ")
        prompt_parts.append("")
        prompt_parts.append("Для КАЖДОГО приема пищи используй ТОЧНО такой формат:")
        prompt_parts.append("")
        prompt_parts.append("🌅 ЗАВТРАК")
        prompt_parts.append("🍽️ [Название блюда]")
        prompt_parts.append("")
        prompt_parts.append("[Краткое описание, 1-2 предложения]")
        prompt_parts.append("")
        prompt_parts.append("⏰ Время приготовления: XX минут")
        prompt_parts.append("👥 Порций: X")
        prompt_parts.append("🔥 Сложность: Легкая/Средняя/Сложная")
        prompt_parts.append("")
        prompt_parts.append("📋 ИНГРЕДИЕНТЫ:")
        prompt_parts.append("• [Ингредиент 1] - [количество]")
        prompt_parts.append("• [Ингредиент 2] - [количество]")
        prompt_parts.append("")
        prompt_parts.append("👨‍🍳 ПРИГОТОВЛЕНИЕ:")
        prompt_parts.append("1. [Шаг первый]")
        prompt_parts.append("2. [Шаг второй]")
        prompt_parts.append("")
        prompt_parts.append("💡 СОВЕТЫ:")
        prompt_parts.append("• [Совет первый]")
        prompt_parts.append("• [Совет второй]")
        prompt_parts.append("")
        prompt_parts.append("📊 ПИЩЕВАЯ ЦЕННОСТЬ (примерно):")
        prompt_parts.append("• Калории: XXX ккал")
        prompt_parts.append("• Белки: XX г")
        prompt_parts.append("• Жиры: XX г")
        prompt_parts.append("• Углеводы: XX г")
        prompt_parts.append("")
        prompt_parts.append("РАЗДЕЛЯЙ ПРИЕМЫ ПИЩИ ДВУМЯ ПУСТЫМИ СТРОКАМИ!")
        prompt_parts.append("")
        prompt_parts.append("Приемы пищи в рационе:")
        prompt_parts.append("1. 🌅 ЗАВТРАК")
        prompt_parts.append("2. ☕ ВТОРОЙ ЗАВТРАК")
        prompt_parts.append("3. 🌞 ОБЕД")
        prompt_parts.append("4. 🍎 ПОЛДНИК")
        prompt_parts.append("5. 🌙 УЖИН")
        prompt_parts.append("")
        prompt_parts.append("В КОНЦЕ рациона добавь общую статистику:")
        prompt_parts.append("")
        prompt_parts.append("📊 ОБЩАЯ СТАТИСТИКА ДНЯ:")
        prompt_parts.append("• Калории: [суммарно] ккал")
        prompt_parts.append("• Белки: [суммарно] г")
        prompt_parts.append("• Жиры: [суммарно] г")
        prompt_parts.append("• Углеводы: [суммарно] г")
        prompt_parts.append("")
        prompt_parts.append("НЕ ИСПОЛЬЗУЙ символы **, ### для выделения!")
        prompt_parts.append("Разделяй приемы пищи двумя пустыми строками.")
        prompt_parts.append("Используй эмодзи для визуального разделения.")
        prompt_parts.append("Убедись, что блюда разнообразные и сбалансированные!")
        
        return "\n".join(prompt_parts)
    
    def test_connection(self) -> bool:
        """
        Тестирование подключения к GPT API
        """
        try:
            headers = {
                "Authorization": f"Api-Key {self.api_key}",
                "Content-Type": "application/json"
            }
            
            data = {
                "modelUri": self.model_uri,
                "completionOptions": {
                    "temperature": 0.1,
                    "maxTokens": 10
                },
                "messages": [
                    {
                        "role": "user",
                        "text": "Тест"
                    }
                ]
            }
            
            response = requests.post(
                url=self.completion_url,
                headers=headers,
                json=data,
                timeout=10
            )
            
            return response.status_code == 200
            
        except Exception as e:
            logger.error(f"Ошибка теста подключения к GPT API: {e}")
            return False

# Создаем глобальный экземпляр сервиса
gpt_service = GPTService()