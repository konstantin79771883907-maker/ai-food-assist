"""
Модуль управления памятью бота
Отвечает за запоминание рецептов, избегание повторов и контекст диалога
"""
import logging
import hashlib
import json
import re
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from database import db_manager

logger = logging.getLogger(__name__)

class RecipeMemoryManager:
    """
    Менеджер для работы с памятью о рецептах
    """
    
    def __init__(self):
        self.recipe_extractors = {
            'recipe': self._extract_recipe_metadata,
            'daily_ration': self._extract_ration_metadata
        }
    
    def generate_recipe_hash(self, recipe_text: str) -> str:
        """
        Генерация уникального хэша для рецепта
        
        Args:
            recipe_text: текст рецепта
            
        Returns:
            MD5 хэш нормализованного текста
        """
        try:
            # Нормализация текста для более стабильного хэширования
            normalized = self._normalize_recipe_text(recipe_text)
            
            # Создаем хэш
            return hashlib.md5(normalized.encode('utf-8')).hexdigest()
            
        except Exception as e:
            logger.error(f"Ошибка генерации хэша рецепта: {e}")
            # Возвращаем хэш исходного текста в случае ошибки
            return hashlib.md5(recipe_text.encode('utf-8')).hexdigest()
    
    def _normalize_recipe_text(self, text: str) -> str:
        """
        Нормализация текста рецепта для сравнения
        
        Args:
            text: текст рецепта
            
        Returns:
            Нормализованный текст
        """
        # Приводим к нижнему регистру
        normalized = text.lower()
        
        # Убираем лишние пробелы
        normalized = re.sub(r'\s+', ' ', normalized)
        
        # Убираем знаки пунктуации (кроме точек для структуры)
        normalized = re.sub(r'[^\w\s\.]', ' ', normalized)
        
        # Убираем числовые значения (количества, время)
        normalized = re.sub(r'\b\d+\s*(г|кг|мл|л|шт|ч\.л|ст\.л|минут|часов?)\b', '', normalized)
        normalized = re.sub(r'\b\d+\b', '', normalized)
        
        # Убираем эмодзи и специальные символы
        normalized = re.sub(r'[^\x00-\x7F]+', '', normalized)
        
        # Оставляем только первые 500 символов для хэширования
        # (этого достаточно для уникальности, но не для полного содержания)
        return normalized[:500].strip()
    
    def extract_recipe_metadata(self, recipe_text: str, recipe_type: str = 'recipe') -> Dict[str, Any]:
        """
        Извлечение метаданных из рецепта
        
        Args:
            recipe_text: текст рецепта
            recipe_type: тип ('recipe' или 'daily_ration')
            
        Returns:
            Словарь с метаданными
        """
        extractor = self.recipe_extractors.get(recipe_type, self._extract_recipe_metadata)
        return extractor(recipe_text)
    
    def _extract_recipe_metadata(self, recipe_text: str) -> Dict[str, Any]:
        """
        Извлечение метаданных из обычного рецепта
        
        Args:
            recipe_text: текст рецепта
            
        Returns:
            Словарь с метаданными
        """
        metadata = {
            'recipe_title': None,
            'category': None,
            'ingredients_summary': [],
            'cooking_time': None,
            'difficulty': None
        }
        
        try:
            lines = recipe_text.split('\n')
            
            # Ищем название рецепта (обычно начинается с 🍽️)
            for line in lines:
                if line.startswith('🍽️'):
                    metadata['recipe_title'] = line.replace('🍽️', '').strip()
                    break
            
            # Ищем время приготовления
            for line in lines:
                if '⏰' in line:
                    time_match = re.search(r'⏰.*?(\d+)\s*минут', line)
                    if time_match:
                        metadata['cooking_time'] = f"{time_match.group(1)} минут"
                    break
            
            # Ищем сложность
            for line in lines:
                if '🔥' in line:
                    difficulty_match = re.search(r'🔥.*?(Легкая|Средняя|Сложная)', line)
                    if difficulty_match:
                        metadata['difficulty'] = difficulty_match.group(1)
                    break
            
            # Извлекаем основные ингредиенты (первые 5-7)
            ingredients_section = False
            for line in lines:
                if '📋' in line or 'ИНГРЕДИЕНТЫ' in line.upper():
                    ingredients_section = True
                    continue
                
                if ingredients_section:
                    if line.strip().startswith('•') or line.strip().startswith('-'):
                        # Извлекаем название ингредиента (без количества)
                        ingredient = re.sub(r'[-•]\s*', '', line.strip())
                        ingredient = re.sub(r'\s*[-–—]\s*.*$', '', ingredient)  # Убираем количество
                        ingredient = re.sub(r'\d.*$', '', ingredient).strip()  # Убираем цифры
                        
                        if ingredient and len(metadata['ingredients_summary']) < 7:
                            metadata['ingredients_summary'].append(ingredient.lower())
                    elif line.strip() == '' and metadata['ingredients_summary']:
                        # Конец секции ингредиентов
                        break
            
            # Определяем категорию по названию
            title = metadata['recipe_title'] or ''
            title_lower = title.lower()
            
            if any(word in title_lower for word in ['суп', 'борщ', 'щи', 'рассольник']):
                metadata['category'] = 'soup'
            elif any(word in title_lower for word in ['салат', 'закуска', 'тартар']):
                metadata['category'] = 'salad'
            elif any(word in title_lower for word in ['завтрак', 'омлет', 'каша', 'блин']):
                metadata['category'] = 'breakfast'
            elif any(word in title_lower for word in ['десерт', 'торт', 'пирог', 'печенье']):
                metadata['category'] = 'dessert'
            elif any(word in title_lower for word in ['мясо', 'куриц', 'говядин', 'свинин']):
                metadata['category'] = 'meat'
            elif any(word in title_lower for word in ['рыб', 'лосос', 'форель', 'кревет']):
                metadata['category'] = 'fish'
            else:
                metadata['category'] = 'main_dish'
                
        except Exception as e:
            logger.error(f"Ошибка извлечения метаданных рецепта: {e}")
        
        return metadata
    
    def _extract_ration_metadata(self, ration_text: str) -> Dict[str, Any]:
        """
        Извлечение метаданных из рациона на день
        
        Args:
            ration_text: текст рациона
            
        Returns:
            Словарь с метаданными
        """
        metadata = {
            'recipe_title': "Рацион на день",
            'category': 'daily_ration',
            'ingredients_summary': [],
            'cooking_time': None,
            'difficulty': None
        }
        
        try:
            # Извлекаем ингредиенты из всех блюд рациона
            lines = ration_text.split('\n')
            ingredients_section = False
            
            for line in lines:
                if '📋' in line or 'ИНГРЕДИЕНТЫ' in line.upper():
                    ingredients_section = True
                    continue
                
                if ingredients_section:
                    if line.strip().startswith('•') or line.strip().startswith('-'):
                        ingredient = re.sub(r'[-•]\s*', '', line.strip())
                        ingredient = re.sub(r'\s*[-–—]\s*.*$', '', ingredient)
                        ingredient = re.sub(r'\d.*$', '', ingredient).strip()
                        
                        if ingredient and len(metadata['ingredients_summary']) < 10:
                            metadata['ingredients_summary'].append(ingredient.lower())
                    elif line.strip() == '' and '🍽️' not in line:
                        ingredients_section = False
                
                # Сбрасываем флаг при начале нового блюда
                if '🍽️' in line:
                    ingredients_section = False
                    
        except Exception as e:
            logger.error(f"Ошибка извлечения метаданных рациона: {e}")
        
        return metadata
    
    def record_recipe_shown(self, user_id: int, recipe_text: str, 
                          recipe_type: str = 'recipe') -> bool:
        """
        Запись показа рецепта в историю
        
        Args:
            user_id: ID пользователя
            recipe_text: текст рецепта
            recipe_type: тип рецепта
            
        Returns:
            True если успешно записано
        """
        try:
            # Генерируем хэш рецепта
            recipe_hash = self.generate_recipe_hash(recipe_text)
            
            # Извлекаем метаданные
            metadata = self.extract_recipe_metadata(recipe_text, recipe_type)
            
            # Сохраняем в базу данных
            success = db_manager.add_recipe_to_history(
                user_id=user_id,
                recipe_hash=recipe_hash,
                recipe_content=recipe_text,
                recipe_title=metadata['recipe_title'],
                recipe_type=recipe_type,
                category=metadata['category'],
                ingredients_summary=metadata['ingredients_summary'],
                cooking_time=metadata['cooking_time'],
                difficulty=metadata['difficulty']
            )
            
            if success:
                logger.info(f"Рецепт записан в историю для пользователя {user_id}")
            else:
                logger.warning(f"Не удалось записать рецепт в историю для пользователя {user_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Ошибка записи рецепта в историю: {e}")
            return False
    
    def get_avoidance_prompt(self, user_id: int, days: int = 30) -> str:
        """
        Создание промпта для избегания повторных рецептов
        
        Args:
            user_id: ID пользователя
            days: за сколько дней брать историю
            
        Returns:
            Текст промпта или пустая строка
        """
        try:
            # Получаем названия последних рецептов
            recent_titles = db_manager.get_recipe_titles_for_period(user_id, days)
            
            if not recent_titles:
                return ""
            
            # Формируем промпт
            titles_str = ", ".join(recent_titles[:5])  # Берем только 5 последних
            
            prompt = (
                "\n\n=== ИСТОРИЯ ПОЛЬЗОВАТЕЛЯ ===\n"
                f"Пользователь недавно уже видел эти рецепты: {titles_str}\n"
                "Пожалуйста, предложи СОВЕРШЕННО ДРУГИЕ рецепты, не похожие на эти.\n"
                "Избегай повторения одних и тех же ингредиентов в одинаковых сочетаниях.\n"
                "Если предлагаешь похожее блюдо, сделай его значительно отличающимся по:\n"
                "- основным ингредиентам\n"
                "- способу приготовления\n"
                "- соусам и приправам\n"
                "- подаче\n"
            )
            
            return prompt
            
        except Exception as e:
            logger.error(f"Ошибка создания промпта избегания: {e}")
            return ""
    
    def is_recipe_too_similar(self, user_id: int, recipe_text: str, 
                            threshold: float = 0.7) -> Tuple[bool, Optional[str]]:
        """
        Проверка, не слишком ли похож рецепт на ранее показанные
        
        Args:
            user_id: ID пользователя
            recipe_text: текст нового рецепта
            threshold: порог схожести (0-1)
            
        Returns:
            Кортеж (слишком ли похож, название похожего рецепта)
        """
        try:
            # Получаем историю рецептов
            history = db_manager.get_recent_recipe_history(user_id, days=30, limit=20)
            
            if not history:
                return (False, None)
            
            # Нормализуем новый рецепт
            new_normalized = self._normalize_recipe_text(recipe_text)
            new_words = set(new_normalized.split())
            
            # Сравниваем с каждым рецептом из истории
            for old_recipe in history:
                old_normalized = self._normalize_recipe_text(old_recipe['recipe_content'])
                old_words = set(old_normalized.split())
                
                # Вычисляем схожесть по коэффициенту Жаккара
                if new_words and old_words:
                    intersection = len(new_words.intersection(old_words))
                    union = len(new_words.union(old_words))
                    similarity = intersection / union if union > 0 else 0
                    
                    if similarity > threshold:
                        return (True, old_recipe['recipe_title'])
            
            return (False, None)
            
        except Exception as e:
            logger.error(f"Ошибка проверки схожести рецептов: {e}")
            return (False, None)

class DialogueMemoryManager:
    """
    Менеджер для работы с памятью диалога
    """
    
    def __init__(self):
        self.term_glossary = self._load_culinary_glossary()
    
    def _load_culinary_glossary(self) -> Dict[str, str]:
        """
        Загрузка глоссария кулинарных терминов
        
        Returns:
            Словарь термин->объяснение
        """
        glossary = {
            "панировка": "Обваливание продукта в сухой посыпке (сухари, мука, "
                        "кукурузная крупа) перед жаркой для образования "
                        "хрустящей корочки. Пример: куриные наггетсы "
                        "панируют в сухарях перед жаркой.",
            
            "пассировать": "Быстрое обжаривание на среднем огне с небольшим "
                          "количеством жира до мягкости и прозрачности, "
                          "обычно применяется для лука и моркови. "
                          "Пример: лук пассируют 5-7 минут до золотистого цвета.",
            
            "бланшировать": "Кратковременная обработка кипятком или паром "
                           "с последующим охлаждением в ледяной воде для "
                           "сохранения цвета и текстуры. "
                           "Пример: брокколи бланшируют 2-3 минуты.",
            
            "мариновать": "Выдерживание продукта в маринаде (кислота + масло + специи) "
                         "для придания вкуса и мягкости. "
                         "Пример: курицу маринуют в йогурте с лимонным соком.",
            
            "запекать": "Приготовление в духовке при сухом жаре. "
                       "Пример: картофель запекают при 180°C 40-50 минут.",
            
            "тушить": "Медленное приготовление в небольшом количестве жидкости "
                     "под крышкой на слабом огне. "
                     "Пример: мясо тушат в соусе 1,5-2 часа.",
            
            "варьировать": "Изменять рецепт, заменяя ингредиенты на аналогичные. "
                         "Пример: можно варьировать рецепт, заменив говядину на курицу.",
            
            "карамелизировать": "Обжаривание с сахаром до образования карамели. "
                              "Пример: лук карамелизируют с сахаром 15-20 минут.",
            
            "взбивать": "Интенсивно перемешивать для насыщения воздухом. "
                       "Пример: сливки взбивают до устойчивых пиков.",
            
            "замешивать": "Вымешивать тесто до однородной эластичной консистенции. "
                        "Пример: тесто для хлеба замешивают 10-15 минут."
        }
        
        return glossary
    
    def classify_question(self, question_text: str) -> Dict[str, Any]:
        """
        Классификация вопроса пользователя
        
        Args:
            question_text: текст вопроса
            
        Returns:
            Словарь с классификацией
        """
        question_lower = question_text.lower()
        
        # Проверяем, является ли вопрос о кулинарном термине
        for term in self.term_glossary.keys():
            if term in question_lower:
                return {
                    'type': 'culinary_term',
                    'term': term,
                    'confidence': 0.9
                }
        
        # Паттерны для определения типа вопроса
        patterns = {
            'term_explanation': [
                r'что\s+(такое|значит|означает)',
                r'объясни\s+(термин|слово)',
                r'как\s+понять',
                r'расшифруй'
            ],
            'recipe_step': [
                r'как\s+(сделать|приготовить|нарезать|варить|жарить|печь)',
                r'сколько\s+(времени|варить|жарить|печь)',
                r'при\s+какой\s+температуре',
                r'какой\s+огонь'
            ],
            'ingredient_substitution': [
                r'чем\s+заменить',
                r'нет\s+(ингредиента|продукта)',
                r'альтернатива\s+для',
                r'можно\s+ли\s+без',
                r'что\s+вместо'
            ],
            'recipe_variation': [
                r'как\s+изменить',
                r'другой\s+вариант',
                r'менее\s+(калорийный|жирный)',
                r'вегетарианский\s+вариант',
                r'как\s+упростить'
            ],
            'nutrition_info': [
                r'сколько\s+калорий',
                r'пищевая\s+ценность',
                r'белк|жир|углевод',
                r'полезно\s+ли'
            ]
        }
        
        for q_type, pattern_list in patterns.items():
            for pattern in pattern_list:
                if re.search(pattern, question_lower):
                    return {
                        'type': q_type,
                        'confidence': 0.8
                    }
        
        # Если не нашли специфичный тип
        return {
            'type': 'general_question',
            'confidence': 0.5
        }
    
    def explain_culinary_term(self, term: str, context_recipe: str = None) -> str:
        """
        Объяснение кулинарного термина
        
        Args:
            term: термин для объяснения
            context_recipe: контекстный рецепт, если есть
            
        Returns:
            Объяснение термина
        """
        if term in self.term_glossary:
            explanation = self.term_glossary[term]
            
            response = f"📚 *{term.upper()}*\n\n{explanation}"
            
            # Добавляем контекст из рецепта, если есть
            if context_recipe:
                # Ищем упоминание термина в рецепте
                lines = context_recipe.split('\n')
                for i, line in enumerate(lines):
                    if term in line.lower():
                        # Нашли упоминание, берем эту строку и следующую
                        context_line = line.strip()
                        if i + 1 < len(lines):
                            next_line = lines[i + 1].strip()
                            if next_line:
                                response += f"\n\n📝 *В вашем рецепте:*\n{context_line}\n{next_line}"
                        else:
                            response += f"\n\n📝 *В вашем рецепте:*\n{context_line}"
                        break
            
            # Добавляем практический совет
            practical_tips = {
                "панировка": "• Для лучшей панировки: мука → яйцо → сухари\n• Можно добавить в панировку специи\n• Для хрустящей корочки дайте постоять 5 минут перед жаркой",
                "пассировать": "• Не пережаривайте, иначе будет горчить\n• Добавляйте щепотку соли для выделения сока\n• Используйте средний огонь",
                "бланшировать": "• Добавьте в воду соль для сохранения цвета\n• Сразу перекладывайте в ледяную воду\n• Не передерживайте, овощи должны остаться хрустящими"
            }
            
            if term in practical_tips:
                response += f"\n\n💡 *Практические советы:*\n{practical_tips[term]}"
            
            return response
        else:
            # Если термина нет в глоссарии
            return f"📚 Термин *{term}* не найден в моей базе знаний. Попробуйте спросить иначе или уточнить, что именно вас интересует."
    
    def record_conversation(self, user_id: int, user_message: str, 
                          bot_response: str, context_recipe_id: int = None) -> None:
        """
        Запись диалога в историю
        
        Args:
            user_id: ID пользователя
            user_message: сообщение пользователя
            bot_response: ответ бота
            context_recipe_id: ID контекстного рецепта
        """
        try:
            # Добавляем сообщение пользователя
            message_id = db_manager.add_conversation_message(
                user_id=user_id,
                message_type='user_query',
                message_text=user_message,
                context_recipe_id=context_recipe_id
            )
            
            # Добавляем ответ бота с ссылкой на сообщение пользователя
            if message_id:
                db_manager.add_conversation_message(
                    user_id=user_id,
                    message_type='bot_response',
                    message_text=bot_response,
                    context_recipe_id=context_recipe_id,
                    parent_message_id=message_id
                )
            
            logger.info(f"Диалог записан для пользователя {user_id}")
            
        except Exception as e:
            logger.error(f"Ошибка записи диалога: {e}")
    
    def get_conversation_context(self, user_id: int, minutes: int = 30) -> List[Dict[str, Any]]:
        """
        Получение контекста последнего диалога
        
        Args:
            user_id: ID пользователя
            minutes: за сколько минут брать историю
            
        Returns:
            Список сообщений
        """
        return db_manager.get_recent_conversation(user_id, limit=5, minutes=minutes)

# Глобальные экземпляры менеджеров памяти
recipe_memory_manager = RecipeMemoryManager()
dialogue_memory_manager = DialogueMemoryManager()