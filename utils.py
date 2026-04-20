"""
Вспомогательные утилиты для бота
Содержит общие функции, которые могут использоваться в разных модулях
"""
import asyncio
import logging
import re
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

async def send_typing_action(context, chat_id: int) -> None:
    """
    Отправка действия "печатает" в чат
    
    Args:
        context: контекст бота
        chat_id: ID чата
    """
    try:
        await context.bot.send_chat_action(chat_id=chat_id, action="typing")
    except Exception as e:
        logger.error(f"Ошибка отправки действия печати: {e}")

async def send_slowly(text: str, context, chat_id: int, delay: float = 0.05) -> None:
    """
    Отправка текста символ за символом (эффект печатания)
    
    Args:
        text: текст для отправки
        context: контекст бота
        chat_id: ID чата
        delay: задержка между символами в секундах
    """
    # Отправляем действие печати
    await send_typing_action(context, chat_id)
    
    # Разбиваем текст на части для отправки
    message_parts = []
    current_part = ""
    
    for char in text:
        current_part += char
        # Если текущая часть становится слишком длинной, сохраняем её
        if len(current_part.encode('utf-8')) > 4000:  # Ограничение Telegram
            message_parts.append(current_part[:-1])  # Убираем последний символ
            current_part = char
    
    # Добавляем последнюю часть
    if current_part:
        message_parts.append(current_part)
    
    # Отправляем каждую часть с задержкой
    for part in message_parts:
        if part.strip():  # Отправляем только непустые части
            await asyncio.sleep(delay)
            await context.bot.send_message(chat_id=chat_id, text=part)

def validate_products_list(products: str) -> List[str]:
    """
    Валидация и очистка списка продуктов
    
    Args:
        products: строка с продуктами через запятую
        
    Returns:
        Список очищенных и нормализованных продуктов
    """
    if not products:
        return []
    
    # Разбиваем строку на продукты
    raw_products = products.split(',')
    
    # Очищаем каждый продукт и нормализуем
    clean_products = []
    for product in raw_products:
        cleaned = product.strip().lower()  # Убираем пробелы и приводим к нижнему регистру
        if cleaned and cleaned not in clean_products:  # Проверяем на пустоту и дубликаты
            clean_products.append(cleaned)
    
    return clean_products

def format_recipe_response(text: str) -> str:
    """
    Постобработка ответа от GPT для улучшения читаемости
    """
    if not text:
        return text
    
    # Определяем, является ли текст рационом на день
    is_daily_ration = "РАЦИОН НА ДЕНЬ" in text.upper() or "📅 РАЦИОН НА ДЕНЬ" in text
    
    # Упрощенная обработка - только убираем лишние пробелы и пустые строки
    lines = text.split('\n')
    cleaned_lines = []
    
    for line in lines:
        line = line.strip()
        
        # Пропускаем совсем пустые строки только если предыдущая была не пустой
        if not line:
            if cleaned_lines and cleaned_lines[-1] != '':
                cleaned_lines.append('')
            continue
        
        cleaned_lines.append(line)
    
    # Собираем текст обратно
    result = '\n'.join(cleaned_lines)
    
    # Убираем слишком много подряд идущих пустых строк
    result = re.sub(r'\n{4,}', '\n\n\n', result)
    
    return result.strip()


def _process_daily_ration(text: str) -> str:
    """
    Обработка рациона на день
    Только убираем дублированные эмодзи
    """
    category_emojis = ['⏰', '👥', '🔥', '📋', '👨‍🍳', '💡', '📊', '🍽️']
    
    lines = text.split('\n')
    cleaned_lines = []
    
    for line in lines:
        line = line.strip()
        
        if not line:
            if not cleaned_lines or cleaned_lines[-1] != '':
                cleaned_lines.append('')
            continue
        
        # Убираем дублированные эмодзи в начале строки
        for emoji in category_emojis:
            duplicate_pattern = rf'^{re.escape(emoji)}\s*{re.escape(emoji)}'
            if re.search(duplicate_pattern, line):
                line = re.sub(duplicate_pattern, emoji, line)
        
        cleaned_lines.append(line)
    
    # Собираем текст обратно
    result = '\n'.join(cleaned_lines)
    
    # Убираем лишние пустые строки
    result = re.sub(r'\n{3,}', '\n\n', result)
    
    return result.strip()


def _process_product_recipes(text: str) -> str:
    """
    Минимальная обработка рецептов по продуктам
    Только убираем явные ошибки
    """
    # Убираем маркдаун
    text = re.sub(r'###|\*\*|\*', '', text)
    
    # Убираем "Рецепт 1:", "Рецепт 2:" и т.д.
    text = re.sub(r'Рецепт\s*\d+\.?\s*:', '', text)
    
    # Заменяем точки с запятой в конце ингредиентов на точки
    text = re.sub(r';\s*$', '.', text, flags=re.MULTILINE)
    
    # Заменяем "Ингредиенты:" на "📋 ИНГРЕДИЕНТЫ:" если нет эмодзи
    if '📋' not in text and 'Ингредиенты:' in text:
        text = text.replace('Ингредиенты:', '📋 ИНГРЕДИЕНТЫ:')
    
    # Заменяем "Приготовление:" на "👨‍🍳 ПРИГОТОВЛЕНИЕ:" если нет эмодзи
    if '👨‍🍳' not in text and 'Приготовление:' in text:
        text = text.replace('Приготовление:', '👨‍🍳 ПРИГОТОВЛЕНИЕ:')
    
    # Заменяем "Советы:" на "💡 СОВЕТЫ:" если нет эмодзи
    if '💡' not in text and 'Советы:' in text:
        text = text.replace('Советы:', '💡 СОВЕТЫ:')
    
    # Заменяем "Пищевая ценность:" на "📊 ПИЩЕВАЯ ЦЕННОСТЬ:" если нет эмодзи
    if '📊' not in text and 'Пищевая ценность:' in text:
        text = text.replace('Пищевая ценность:', '📊 ПИЩЕВАЯ ЦЕННОСТЬ:')
    
    # Убираем лишние пустые строки
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    return text.strip()


def format_user_settings(settings: Dict[str, Any]) -> str:
    """
    Форматирование настроек пользователя для отображения
    
    Args:
        settings: словарь с настройки пользователя
        
    Returns:
        Форматированная строка с настройками
    """
    dietary = settings.get('dietary_restrictions', {})
    exclusions = settings.get('excluded_products', [])
    
    formatted = "📋 *Ваши настройки*\n\n"
    
    # Диетические ограничения
    all_exclusions = []
    all_exclusions.extend(dietary.get('allergies', []))
    all_exclusions.extend(dietary.get('dislikes', []))
    all_exclusions.extend(exclusions)
    
    formatted += f"*🚫 Исключения* ({len(all_exclusions)}):\n"
    if all_exclusions:
        formatted += f"{chr(10).join(['• ' + item for item in all_exclusions[:10]])}\n"  # Показываем максимум 10
        if len(all_exclusions) > 10:
            formatted += f"... и ещё {len(all_exclusions) - 10} продуктов\n"
    else:
        formatted += "Нет исключений\n"
    
    # Цели - преобразуем коды в русские названия
    goals = settings.get('goals', [])
    goal_names = {
        'weight_loss': '📉 Похудение',
        'muscle_gain': '📈 Набор мышечной массы',
        'weight_maintenance': '⚖️ Поддержание веса',
        'health': '💪 Здоровье',
        'budget': '💰 Экономия',
        'quick_meals': '⏰ Быстрое приготовление'
    }
    readable_goals = [goal_names.get(goal, goal) for goal in goals]
    formatted += f"\n*🎯 Цели*: {', '.join(readable_goals) if goals else 'не указаны'}\n"
    
    # Уровень - преобразуем код в русское название
    level = settings.get('cooking_level', 'не указан')
    level_names = {
        'beginner': '👶 Новичок',
        'intermediate': '👨‍🍳 Средний',
        'expert': '👨‍🍳‍♂️ Профессионал'
    }
    readable_level = level_names.get(level, level)
    formatted += f"*👨‍🍳 Уровень готовки*: {readable_level}\n"
    
    # Оборудование - преобразуем коды в русские названия
    equipment = settings.get('equipment', [])
    equipment_names = {
        'gas_stove': '🔥 Газовая плита',
        'electric_stove': '🔥 Электроплита',
        'oven': '🍞 Духовка',
        'microwave': '💨 Микроволновка',
        'pan': '🍳 Сковорода',
        'pot': '🥄 Кастрюля',
        'slow_cooker': '🥄 Медленная варка',
        'air_fryer': '💨 Электрофритюрница',
        'blender': '🌀 Блендер',
        'meat_grinder': '🔪 Мясорубка',
        'steamer': '🧺 Пароварка',
        'tongs': '🥄 Щипцы'
    }
    readable_equipment = [equipment_names.get(eq, eq) for eq in equipment]
    formatted += f"*🍳 Оборудование*: {', '.join(readable_equipment[:5])}"  # Показываем максимум 5
    if len(readable_equipment) > 5:
        formatted += f" и ещё {len(readable_equipment) - 5}..."
    formatted += "\n"
    
    # Предпочтения - преобразуем коды в русские названия
    preferences = settings.get('meal_preferences', [])
    pref_names = {
        'spicy': '🌶️ Острое',
        'comfort_food': '🏠 Домашняя еда',
        'quick': '⏱️ Быстрое',
        'healthy': '🥗 Здоровое',
        'exotic': '🍔 Необычное',
        'sweet': '🍰 Сладкое'
    }
    readable_prefs = [pref_names.get(pref, pref) for pref in preferences]
    formatted += f"*❤️ Предпочтения*: {', '.join(readable_prefs) if preferences else 'не указаны'}\n"
    
    formatted += "\n_Изменить: /settings_"
    
    return formatted


def normalize_product_name(product: str) -> str:
    """
    Нормализация названия продукта для сравнения
    
    Args:
        product: название продукта
        
    Returns:
        Нормализованное название
    """
    # Убираем лишние слова и нормализуем
    product = product.lower().strip()
    
    # Убираем часто встречающиеся префиксы
    prefixes_to_remove = ['свежий', 'свежая', 'вареный', 'жареный', 'сушеный', 'маринованный']
    for prefix in prefixes_to_remove:
        if product.startswith(prefix):
            product = product[len(prefix):].strip()
    
    # Убираем лишние пробелы
    product = ' '.join(product.split())
    
    return product