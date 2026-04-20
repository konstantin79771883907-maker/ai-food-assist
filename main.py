import json
from utils import send_slowly, validate_products_list, format_user_settings, format_recipe_response
import logging
import asyncio
from telegram import Update, ReplyKeyboardRemove
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
    ContextTypes
)
from dotenv import load_dotenv
import os
import sys  # Добавьте эту строку

# В начале main.py после импортов добавьте:
import traceback
from datetime import datetime

# Настройка логирования с записью в файл
log_formatter = logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

# Создаём директорию для логов, если её нет
os.makedirs('logs', exist_ok=True)

# Создайте логгер для ошибок
error_logger = logging.getLogger('error_logger')
error_logger.setLevel(logging.ERROR)

# Файловый обработчик для ошибок
file_handler = logging.FileHandler('logs/errors.log', encoding='utf-8')
file_handler.setFormatter(log_formatter)
error_logger.addHandler(file_handler)

# Настройка логгера для ошибок
error_logger = logging.getLogger('error_logger')
error_logger.setLevel(logging.ERROR)
error_handler = logging.FileHandler('logs/bot_errors.log', encoding='utf-8')
error_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
error_logger.addHandler(error_handler)

# Логирование всех callback-ов
callback_logger = logging.getLogger('callback_logger')
callback_logger.setLevel(logging.INFO)
callback_handler = logging.FileHandler('logs/callbacks.log', encoding='utf-8')
callback_handler.setFormatter(logging.Formatter('%(asctime)s - %(message)s'))
callback_logger.addHandler(callback_handler)

# Глобальный обработчик исключений
def handle_exception(exc_type, exc_value, exc_traceback):
    error_logger.error("Необработанное исключение", exc_info=(exc_type, exc_value, exc_traceback))
    
sys.excepthook = handle_exception



# Глобальный обработчик исключений
def global_exception_handler(exc_type, exc_value, exc_traceback):
    error_logger.error(
        "Необработанное исключение",
        exc_info=(exc_type, exc_value, exc_traceback)
    )
    # Также выводим в консоль для удобства
    print(f"⛔ КРИТИЧЕСКАЯ ОШИБКА: {exc_type.__name__}: {exc_value}")
    traceback.print_exception(exc_type, exc_value, exc_traceback)

sys.excepthook = global_exception_handler
# Конец добавленного кода для логирования

load_dotenv()

# ВКЛЮЧАЕМ ДЕТАЛЬНОЕ ЛОГИРОВАНИЕ
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.DEBUG  # Меняем на DEBUG для детального отслеживания
)
logger = logging.getLogger(__name__)

# Импорты должны быть правильными
import config
from keyboards import keyboard_manager
from gpt_integration import gpt_service
from user_manager import user_manager
from utils import send_slowly, validate_products_list, format_user_settings

BOT_TOKEN = config.TELEGRAM_BOT_TOKEN

if not BOT_TOKEN:
    raise ValueError("Необходимо задать BOT_TOKEN в .env файле")

USER_STATES = {
    'main_menu': 'main_menu',
    'waiting_for_exclusions': 'waiting_for_exclusions',
    'waiting_for_equipment': 'waiting_for_equipment',
    'waiting_for_manual_exclusions': 'waiting_for_manual_exclusions',
    'waiting_for_manual_equipment': 'waiting_for_manual_equipment'
}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id
    
    await update.message.reply_text(
        text=config.HELLO_MESSAGE,
        reply_markup=keyboard_manager.get_main_menu_keyboard(),
        parse_mode='Markdown'
    )
    
    user_manager.clear_user_state(user_id)
    logger.info(f"Пользователь {user_id} запустил бота")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id
    message_text = update.message.text
    
    user_state = user_manager.get_user_state(user_id)
    
    logger.debug(f"Обработка сообщения: {message_text}, состояние: {user_state}")
    
    if user_state == USER_STATES['waiting_for_manual_exclusions']:
        await handle_manual_exclusions(update, context, message_text)
    elif user_state == USER_STATES['waiting_for_manual_equipment']:
        await handle_manual_equipment(update, context, message_text)
    elif message_text == "🍽️ Рацион на день":
        await generate_daily_ration(update, context)
    elif message_text == "⚙️ Настройки":
        await open_settings_menu(update, context)
    elif message_text == "📊 Мои настройки":
        await show_current_settings(update, context)
    else:
        await generate_recipe_from_message(update, context, message_text)

async def generate_daily_ration(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Генерация полноценного рациона на день
    """
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id
    
    # Получаем настройки пользователя
    user_settings = user_manager.get_user_settings(user_id)
    
    # Отправляем сообщение о генерации
    processing_msg = await update.message.reply_text("⏳ Генерирую рацион на день...")
    
    try:
        logger.info(f"Начинаю генерацию рациона для пользователя {user_id}")
        logger.info(f"Настройки пользователя: {user_settings}")
        
        # Отправляем запрос к GPT для генерации рациона
        daily_ration = gpt_service.generate_daily_ration(user_settings)
        
        # Удаляем сообщение о генерации
        await context.bot.delete_message(chat_id=chat_id, message_id=processing_msg.message_id)
        
        if daily_ration and not daily_ration.startswith("❌"):
            logger.info(f"Рацион получен, длина: {len(daily_ration)} символов")
            
            # Применяем постобработку
            formatted_ration = format_recipe_response(daily_ration)
            
            # Отправляем рацион с эффектом печатания
            await send_slowly(formatted_ration, context, chat_id)
            
            # Отправляем главное меню
            await update.message.reply_text(
                "✅ Рацион на день сгенерирован! Что-нибудь еще?",
                reply_markup=keyboard_manager.get_main_menu_keyboard()
            )
        else:
            logger.error(f"Ошибка генерации рациона: {daily_ration}")
            await update.message.reply_text(
                f"❌ Не удалось сгенерировать рацион на день. {daily_ration or 'Ошибка на стороне GPT API'}",
                reply_markup=keyboard_manager.get_main_menu_keyboard()
            )
            
    except Exception as e:
        logger.error(f"Ошибка генерации рациона на день для пользователя {user_id}: {e}", exc_info=True)
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=processing_msg.message_id)
        except:
            pass
        await update.message.reply_text(
            "❌ Произошла ошибка при генерации рациона. Попробуйте снова.",
            reply_markup=keyboard_manager.get_main_menu_keyboard()
        )

async def generate_recipe_from_message(update: Update, context: ContextTypes.DEFAULT_TYPE, message_text: str) -> None:
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id
    
    products = validate_products_list(message_text)
    
    if not products:
        await update.message.reply_text(
            "❌ Пожалуйста, отправьте список продуктов через запятую.\n\n"
            "Например: картофель, морковь, лук, курица",
            reply_markup=keyboard_manager.get_main_menu_keyboard()
        )
        return
    
    user_settings = user_manager.get_user_settings(user_id)
    
    processing_msg = await update.message.reply_text("⏳ Генерирую рецепты...")
    
    try:
        recipe = gpt_service.generate_recipe(', '.join(products), user_settings)
        
        await context.bot.delete_message(chat_id=chat_id, message_id=processing_msg.message_id)
        
        if recipe:
            # Применяем постобработку
            formatted_recipe = format_recipe_response(recipe)
            
            await send_slowly(formatted_recipe, context, chat_id)
            
            await update.message.reply_text(
                "Рецепты сгенерированы! Что-нибудь еще?",
                reply_markup=keyboard_manager.get_main_menu_keyboard()
            )
        else:
            await update.message.reply_text(
                "❌ Не удалось сгенерировать рецепты. Попробуйте снова.",
                reply_markup=keyboard_manager.get_main_menu_keyboard()
            )
            
    except Exception as e:
        logger.error(f"Ошибка генерации рецепта для пользователя {user_id}: {e}")
        await context.bot.delete_message(chat_id=chat_id, message_id=processing_msg.message_id)
        await update.message.reply_text(
            "❌ Произошла ошибка при генерации рецептов. Попробуйте снова.",
            reply_markup=keyboard_manager.get_main_menu_keyboard()
        )

def build_daily_ration_prompt(settings: dict) -> str:
    """
    Построение системного промпта для генерации рациона на день
    """
    prompt_parts = [
        "Ты — персональный диетолог и шеф-повар.",
        "Твоя задача — составить полноценный рацион на день (завтрак, второй завтрак, обед, полдник и ужин), соответствующий следующим требованиям пользователя:"
    ]
    
    # 1. Диетические ограничения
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
    
    # 2. Уровень готовки
    cooking_level = settings.get('cooking_level', 'intermediate')
    if cooking_level == "beginner":
        prompt_parts.append("- Рецепты должны быть максимально простыми, с пошаговыми инструкциями")
        prompt_parts.append("- Избегай сложных техник и специального оборудования")
    elif cooking_level == "expert":
        prompt_parts.append("- Можно предлагать сложные рецепты с продвинутыми техниками")
        prompt_parts.append("- Можно использовать специальное оборудование")
    
    # 3. Оборудование
    equipment = settings.get('equipment', [])
    if equipment:
        equipment_str = ', '.join(equipment)
        prompt_parts.append(f"- У пользователя есть следующее оборудование: {equipment_str}")
        prompt_parts.append("- Рекомендуй только те рецепты, которые можно приготовить с имеющимся оборудованием")
    
    # 4. Цели
    goals = settings.get('goals', [])
    if 'weight_loss' in goals:
        prompt_parts.append("- Акцент на низкокалорийные, сытные блюда")
    if 'muscle_gain' in goals:
        prompt_parts.append("- Предлагай высокобелковые рецепты")
    
    # 5. Предпочтения
    prefs = settings.get('meal_preferences', [])
    if 'spicy' in prefs:
        prompt_parts.append("- Пользователь любит острое, можешь добавлять специи")
    if 'comfort_food' in prefs:
        prompt_parts.append("- Предлагай уютные, домашние рецепты")
    
    # 6. ФОРМАТ ВЫВОДА ДЛЯ РАЦИОНА НА ДЕНЬ (СТРОГО СОБЛЮДАЙ)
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



async def open_settings_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.debug(f"Открытие меню настроек для пользователя {update.effective_user.id}")
    
    if update.message:
        await update.message.reply_text(
            "⚙️ *Настройки персонализации*\n\nВыберите категорию:",
            reply_markup=keyboard_manager.get_settings_menu_keyboard(),
            parse_mode='Markdown'
        )
    elif update.callback_query:
        await update.callback_query.edit_message_text(
            "⚙️ *Настройки персонализации*\n\nВыберите категорию:",
            reply_markup=keyboard_manager.get_settings_menu_keyboard(),
            parse_mode='Markdown'
        )

async def show_current_settings(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    
    settings = user_manager.get_user_settings(user_id)
    
    formatted_settings = format_user_settings(settings)
    
    await update.message.reply_text(
        formatted_settings,
        reply_markup=keyboard_manager.get_main_menu_keyboard(),
        parse_mode='Markdown'
    )

async def handle_callback_query(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик callback запросов от инлайн-кнопок"""
    try:
        query = update.callback_query
        user_id = query.from_user.id
        callback_data = query.data
        
        # Логируем callback
        callback_logger.info(f"User {user_id}: {callback_data}")
        
        logger.debug(f"ПОЛУЧЕН CALLBACK: {callback_data} от пользователя {user_id}")
        
        # ВАЖНО: Отвечаем на callback сразу, чтобы Telegram знал, что мы получили запрос
        await query.answer()
        
        # Основная логика обработки
        if callback_data == "settings_dietary":
            await query.edit_message_text(
                "🚫 *Диетические ограничения*\n\nВыберите тип ограничений:",
                reply_markup=keyboard_manager.get_dietary_restrictions_keyboard(),
                parse_mode='Markdown'
            )
        elif callback_data == "settings_goals":
            settings = user_manager.get_user_settings(user_id)
            current_goals = settings.get('goals', [])
            await query.edit_message_text(
                "🎯 *Цели питания*\n\nВыберите цели:",
                reply_markup=keyboard_manager.get_goals_keyboard(current_goals),
                parse_mode='Markdown'
            )
        elif callback_data == "settings_cooking_level":
            await query.edit_message_text(
                "👨‍🍳 *Уровень кулинарии*\n\nВыберите ваш уровень:",
                reply_markup=keyboard_manager.get_cooking_level_keyboard(),
                parse_mode='Markdown'
            )
        elif callback_data == "settings_equipment":
            settings = user_manager.get_user_settings(user_id)
            current_equipment = settings.get('equipment', [])
            await query.edit_message_text(
                "🍳 *Оборудование на кухне*\n\nВыберите имеющееся оборудование:",
                reply_markup=keyboard_manager.get_equipment_keyboard(current_equipment),
                parse_mode='Markdown'
            )
        elif callback_data == "settings_preferences":
            settings = user_manager.get_user_settings(user_id)
            current_preferences = settings.get('meal_preferences', [])
            await query.edit_message_text(
                "❤️ *Вкусовые предпочтения*\n\nВыберите ваши предпочтения:",
                reply_markup=keyboard_manager.get_preferences_keyboard(current_preferences),
                parse_mode='Markdown'
            )
        elif callback_data == "settings_reset":
            success = user_manager.reset_user_settings(user_id)
            if success:
                await query.edit_message_text(
                    "✅ Все настройки сброшены к значениям по умолчанию!",
                    reply_markup=keyboard_manager.get_settings_menu_keyboard()
                )
            else:
                await query.edit_message_text(
                    "❌ Ошибка сброса настроек. Попробуйте снова.",
                    reply_markup=keyboard_manager.get_settings_menu_keyboard()
                )
        elif callback_data == "settings_main":
            await query.edit_message_text(
                "⚙️ *Настройки персонализации*\n\nВыберите категориу:",
                reply_markup=keyboard_manager.get_settings_menu_keyboard(),
                parse_mode='Markdown'
            )
        elif callback_data == "back_to_main":
            await query.edit_message_text(
                config.HELLO_MESSAGE,
                reply_markup=keyboard_manager.get_main_menu_keyboard(),
                parse_mode='Markdown'
            )
        
        # Диетические ограничения - категории
        elif callback_data == "dietary_allergies":
            await handle_dietary_category(query, context, user_id, "allergies")
        elif callback_data == "dietary_intolerances":
            await handle_dietary_category(query, context, user_id, "intolerances")
        elif callback_data == "dietary_dislikes":
            await handle_dietary_category(query, context, user_id, "dislikes")
        elif callback_data == "dietary_religious":
            await handle_dietary_category(query, context, user_id, "religious")
        elif callback_data == "dietary_health":
            await handle_dietary_category(query, context, user_id, "health")
        
        # Кнопки действий в меню исключений
        elif callback_data == "exclude_manual":
            await handle_manual_exclusions_request(query, context)
        elif callback_data == "exclude_save":
            await handle_exclusions_save(query, context, user_id)
        elif callback_data == "exclude_clear":
            await handle_exclusions_clear(query, context, user_id)
        elif callback_data == "exclude_back":
            await query.edit_message_text(
                "🚫 *Диетические ограничения*\n\nВыберите тип ограничений:",
                reply_markup=keyboard_manager.get_dietary_restrictions_keyboard(),
                parse_mode='Markdown'
            )
        
        # Кнопки действий в меню оборудования
        elif callback_data == "equip_manual":
            await handle_manual_equipment_request(query, context)
        elif callback_data == "equip_save":
            await handle_equipment_save(query, context, user_id)
        elif callback_data == "equip_clear":
            await handle_equipment_clear(query, context, user_id)
        
        # Кнопки действий в меню целей
        elif callback_data == "goal_save":
            await handle_goal_save(query, context, user_id)
        
        # Кнопки действий в меню предпочтений
        elif callback_data == "pref_save":
            await handle_preference_save(query, context, user_id)
        
        # Выбор элементов (продуктов, оборудования, целей, уровней, предпочтений)
        elif callback_data.startswith("exclude_"):
            await handle_exclusion_selection(query, context, callback_data)
        elif callback_data.startswith("equip_"):
            await handle_equipment_selection(query, context, callback_data)
        elif callback_data.startswith("goal_"):
            await handle_goal_selection(query, context, callback_data)
        elif callback_data.startswith("level_"):
            await handle_cooking_level_selection(query, context, callback_data)
        elif callback_data.startswith("pref_"):
            await handle_preference_selection(query, context, callback_data)
        else:
            logger.warning(f"Неизвестный callback: {callback_data}")
            await query.answer(text="❌ Неизвестная команда")
            
    except Exception as e:
        logger.error(f"Ошибка в обработке callback: {e}", exc_info=True)
        try:
            await query.answer(text="❌ Произошла ошибка")
        except:
            pass

async def handle_dietary_category(query, context, user_id: int, category: str) -> None:
    """
    Обработка выбора категории диетических ограничений
    """
    settings = user_manager.get_user_settings(user_id)
    
    # Преобразуем название категории для отображения
    category_names = {
        'allergies': 'Аллергии',
        'intolerances': 'Непереносимости',
        'dislikes': 'Нелюбимые продукты',
        'religious': 'Религиозные ограничения',
        'health': 'Ограничения по здоровью'
    }
    
    display_name = category_names.get(category, category)
    
    # Получаем текущие исключения для категории
    current_items = settings.get('dietary_restrictions', {}).get(category, [])
    
    # Отправляем клавиатуру для выбора исключений
    await query.edit_message_text(
        f"🚫 *{display_name.upper()}*\n\nВыберите продукты для исключения:",
        reply_markup=keyboard_manager.get_exclusion_keyboard(category, current_items),
        parse_mode='Markdown'
    )
    
    # Сохраняем информацию о текущей категории
    user_manager.set_temp_data(user_id, 'current_dietary_category', category)

async def handle_exclusion_selection(query, context, callback_data_param: str) -> None:
    user_id = query.from_user.id
    
    if callback_data_param.startswith("exclude_"):
        product_code = callback_data_param.replace("exclude_", "")
        
        # Получаем текущую категорию диетических ограничений
        current_category = user_manager.get_temp_data(user_id, 'current_dietary_category', 'allergies')
        
        settings = user_manager.get_user_settings(user_id)
        dietary_restrictions = settings.get('dietary_restrictions', {})
        
        # Получаем текущие исключения для категории
        current_items = dietary_restrictions.get(current_category, [])
        
        if product_code in current_items:
            current_items.remove(product_code)
            action = "удалён"
        else:
            current_items.append(product_code)
            action = "добавлен"
        
        # Обновляем настройки
        dietary_restrictions[current_category] = current_items
        settings['dietary_restrictions'] = dietary_restrictions
        user_manager.update_user_settings(user_id, settings)
        
        # Обновляем клавиатуру
        await query.edit_message_reply_markup(
            reply_markup=keyboard_manager.get_exclusion_keyboard(current_category, current_items)
        )
        
        logger.info(f"Продукт {product_code} {action} для пользователя {user_id} в категории {current_category}")

async def handle_manual_exclusions_request(query, context) -> None:
    await query.edit_message_reply_markup(reply_markup=None)
    
    msg = await context.bot.send_message(
        chat_id=query.message.chat_id,
        text="✏️ Введите продукты для исключения через запятую:\n\n"
             "Пример: *вареный лук, горчица, кинза*\n\n"
             "Бот будет избегать эти продукты во всех рецептах.",
        parse_mode="Markdown"
    )
    
    user_manager.set_user_state(query.from_user.id, USER_STATES['waiting_for_manual_exclusions'])
    user_manager.set_temp_data(query.from_user.id, 'message_id', msg.message_id)

async def handle_manual_equipment_request(query, context) -> None:
    await query.edit_message_reply_markup(reply_markup=None)
    
    msg = await context.bot.send_message(
        chat_id=query.message.chat_id,
        text="✏️ Введите оборудование через запятую:\n\n"
             "Пример: *духовка, блендер, мультиварка*\n\n"
             "Бот будет учитывать это оборудование при генерации рецептов.",
        parse_mode="Markdown"
    )
    
    user_manager.set_user_state(query.from_user.id, USER_STATES['waiting_for_manual_equipment'])
    user_manager.set_temp_data(query.from_user.id, 'message_id', msg.message_id)

async def handle_manual_exclusions(update: Update, context: ContextTypes.DEFAULT_TYPE, message_text: str) -> None:
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id
    
    products = validate_products_list(message_text)
    
    if not products:
        await update.message.reply_text(
            "❌ Пожалуйста, введите хотя бы один продукт для исключения.",
            reply_markup=keyboard_manager.get_settings_menu_keyboard()
        )
        user_manager.clear_user_state(user_id)
        return
    
    settings = user_manager.get_user_settings(user_id)
    current_exclusions = settings.get('excluded_products', [])
    
    new_exclusions = current_exclusions + products
    if len(new_exclusions) > 50:
        await update.message.reply_text(
            f"❌ Слишком много исключений. Максимум: {50} продуктов.",
            reply_markup=keyboard_manager.get_settings_menu_keyboard()
        )
        user_manager.clear_user_state(user_id)
        return
    
    final_exclusions = list(set(new_exclusions))
    
    settings['excluded_products'] = final_exclusions
    success = user_manager.update_user_settings(user_id, settings)
    
    if success:
        await update.message.reply_text(
            f"✅ Сохранено! Исключаем: {', '.join(products)}\n\n"
            f"Всего исключений: {len(final_exclusions)}",
            reply_markup=keyboard_manager.get_settings_menu_keyboard()
        )
    else:
        await update.message.reply_text(
            "❌ Ошибка сохранения настроек. Попробуйте снова.",
            reply_markup=keyboard_manager.get_settings_menu_keyboard()
        )
    
    user_manager.clear_user_state(user_id)

async def handle_manual_equipment(update: Update, context: ContextTypes.DEFAULT_TYPE, message_text: str) -> None:
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id
    
    equipment_items = [item.strip() for item in message_text.split(',') if item.strip()]
    
    if not equipment_items:
        await update.message.reply_text(
            "❌ Пожалуйста, введите хотя бы один предмет оборудования.",
            reply_markup=keyboard_manager.get_settings_menu_keyboard()
        )
        user_manager.clear_user_state(user_id)
        return
    
    settings = user_manager.get_user_settings(user_id)
    current_equipment = settings.get('equipment', [])
    
    new_equipment = current_equipment + equipment_items
    if len(new_equipment) > config.MAX_EQUIPMENT_ITEMS:
        await update.message.reply_text(
            f"❌ Слишком много оборудования. Максимум: {config.MAX_EQUIPMENT_ITEMS}.",
            reply_markup=keyboard_manager.get_settings_menu_keyboard()
        )
        user_manager.clear_user_state(user_id)
        return
    
    final_equipment = list(set(new_equipment))
    
    settings['equipment'] = final_equipment
    success = user_manager.update_user_settings(user_id, settings)
    
    if success:
        await update.message.reply_text(
            f"✅ Сохранено! Оборудование: {', '.join(equipment_items)}\n\n"
            f"Всего оборудования: {len(final_equipment)}",
            reply_markup=keyboard_manager.get_settings_menu_keyboard()
        )
    else:
        await update.message.reply_text(
            "❌ Ошибка сохранения оборудования. Попробуйте снова.",
            reply_markup=keyboard_manager.get_settings_menu_keyboard()
        )
    
    user_manager.clear_user_state(user_id)

async def handle_exclusions_save(query, context, user_id: int) -> None:
    settings = user_manager.get_user_settings(user_id)
    
    # Получаем текущую категорию
    current_category = user_manager.get_temp_data(user_id, 'current_dietary_category', 'allergies')
    
    # Преобразуем название категории для отображения
    category_names = {
        'allergies': 'аллергии',
        'intolerances': 'непереносимости',
        'dislikes': 'нелюбимые продукты',
        'religious': 'религиозные ограничения',
        'health': 'ограничения по здоровью'
    }
    
    display_name = category_names.get(current_category, current_category)
    items = settings.get('dietary_restrictions', {}).get(current_category, [])
    
    # Очищаем временные данные
    user_manager.clear_temp_data(user_id, 'current_dietary_category')
    
    await query.edit_message_text(
        f"✅ Исключения сохранены для категории '{display_name}'!\n\n"
        f"Всего исключений: {len(items)}",
        reply_markup=keyboard_manager.get_settings_menu_keyboard()
    )

async def handle_exclusions_clear(query, context, user_id: int) -> None:
    # Получаем текущую категорию
    current_category = user_manager.get_temp_data(user_id, 'current_dietary_category', 'allergies')
    
    settings = user_manager.get_user_settings(user_id)
    dietary_restrictions = settings.get('dietary_restrictions', {})
    dietary_restrictions[current_category] = []
    settings['dietary_restrictions'] = dietary_restrictions
    user_manager.update_user_settings(user_id, settings)
    
    # Преобразуем название категории для отображения
    category_names = {
        'allergies': 'аллергии',
        'intolerances': 'непереносимости',
        'dislikes': 'нелюбимые продукты',
        'religious': 'религиозные ограничения',
        'health': 'ограничения по здоровью'
    }
    
    display_name = category_names.get(current_category, current_category)
    
    await query.edit_message_text(
        f"🗑️ Все исключения удалены для категории '{display_name}'!",
        reply_markup=keyboard_manager.get_exclusion_keyboard(current_category, [])
    )

async def handle_equipment_selection(query, context, callback_data_param: str) -> None:
    user_id = query.from_user.id
    
    if callback_data_param.startswith("equip_"):
        equipment_code = callback_data_param.replace("equip_", "")
        
        settings = user_manager.get_user_settings(user_id)
        equipment = settings.get('equipment', [])
        
        if equipment_code in equipment:
            equipment.remove(equipment_code)
            action = "удалено"
        else:
            equipment.append(equipment_code)
            action = "добавлено"
        
        settings['equipment'] = equipment
        user_manager.update_user_settings(user_id, settings)
        
        await query.edit_message_reply_markup(
            reply_markup=keyboard_manager.get_equipment_keyboard(equipment)
        )
        
        logger.info(f"Оборудование {equipment_code} {action} для пользователя {user_id}")

async def handle_equipment_save(query, context, user_id: int) -> None:
    settings = user_manager.get_user_settings(user_id)
    equipment = settings.get('equipment', [])
    
    await query.edit_message_text(
        f"✅ Оборудование сохранено!\n\n"
        f"В наличии: {', '.join(equipment) if equipment else 'не указано'}",
        reply_markup=keyboard_manager.get_settings_menu_keyboard()
    )

async def handle_equipment_clear(query, context, user_id: int) -> None:
    settings = user_manager.get_user_settings(user_id)
    settings['equipment'] = []
    user_manager.update_user_settings(user_id, settings)
    
    await query.edit_message_text(
        "🗑️ Все оборудование удалено!",
        reply_markup=keyboard_manager.get_equipment_keyboard([])
    )

async def handle_goal_selection(query, context, callback_data_param: str) -> None:
    user_id = query.from_user.id
    
    if callback_data_param.startswith("goal_"):
        goal_code = callback_data_param.replace("goal_", "")
        
        settings = user_manager.get_user_settings(user_id)
        goals = settings.get('goals', [])
        
        if goal_code in goals:
            goals.remove(goal_code)
            action = "удалена"
        else:
            goals.append(goal_code)
            action = "добавлена"
        
        settings['goals'] = list(set(goals))
        user_manager.update_user_settings(user_id, settings)
        
        await query.edit_message_reply_markup(
            reply_markup=keyboard_manager.get_goals_keyboard(goals)
        )
        
        logger.info(f"Цель {goal_code} {action} для пользователя {user_id}")

async def handle_goal_save(query, context, user_id: int) -> None:
    """Сохранение целей питания"""
    settings = user_manager.get_user_settings(user_id)
    goals = settings.get('goals', [])
    
    # Преобразуем коды целей в читаемые названия
    goal_names = {
        'weight_loss': 'похудение',
        'muscle_gain': 'набор мышечной массы',
        'weight_maintenance': 'поддержание веса',
        'health': 'здоровье',
        'budget': 'экономия',
        'quick_meals': 'быстрое приготовление'
    }
    
    readable_goals = [goal_names.get(goal, goal) for goal in goals]
    
    await query.edit_message_text(
        f"✅ Цели питания сохранены!\n\n"
        f"Выбранные цели: {', '.join(readable_goals) if goals else 'не указаны'}",
        reply_markup=keyboard_manager.get_settings_menu_keyboard()
    )

async def handle_cooking_level_selection(query, context, callback_data_param: str) -> None:
    user_id = query.from_user.id
    
    if callback_data_param.startswith("level_"):
        level = callback_data_param.replace("level_", "")
        
        level_mapping = {
            'beginner': 'beginner',
            'intermediate': 'intermediate',
            'expert': 'expert'
        }
        
        if level in level_mapping:
            level_code = level_mapping[level]
            success = user_manager.set_cooking_level(user_id, level_code)
            
            if success:
                level_names = {
                    'beginner': 'новичок',
                    'intermediate': 'средний',
                    'expert': 'профессионал'
                }
                
                await query.edit_message_text(
                    f"✅ Уровень установлен: {level_names[level_code]}",
                    reply_markup=keyboard_manager.get_settings_menu_keyboard()
                )
            else:
                await query.edit_message_text(
                    "❌ Ошибка сохранения уровня. Попробуйте снова.",
                    reply_markup=keyboard_manager.get_settings_menu_keyboard()
                )
        else:
            await query.edit_message_text(
                "❌ Неизвестный уровень. Попробуйте снова.",
                reply_markup=keyboard_manager.get_settings_menu_keyboard()
            )

async def handle_preference_selection(query, context, callback_data_param: str) -> None:
    user_id = query.from_user.id
    
    if callback_data_param.startswith("pref_"):
        pref_code = callback_data_param.replace("pref_", "")
        
        settings = user_manager.get_user_settings(user_id)
        preferences = settings.get('meal_preferences', [])
        
        if pref_code in preferences:
            preferences.remove(pref_code)
            action = "удалено"
        else:
            preferences.append(pref_code)
            action = "добавлено"
        
        settings['meal_preferences'] = list(set(preferences))
        user_manager.update_user_settings(user_id, settings)
        
        await query.edit_message_reply_markup(
            reply_markup=keyboard_manager.get_preferences_keyboard(preferences)
        )
        
        logger.info(f"Предпочтение {pref_code} {action} для пользователя {user_id}")

async def handle_preference_save(query, context, user_id: int) -> None:
    """Сохранение вкусовых предпочтений"""
    settings = user_manager.get_user_settings(user_id)
    preferences = settings.get('meal_preferences', [])
    
    # Преобразуем коды предпочтений в читаемые названия
    pref_names = {
        'spicy': 'острое',
        'comfort_food': 'домашняя еда',
        'quick': 'быстрое приготовление',
        'healthy': 'здоровое',
        'exotic': 'необычное',
        'sweet': 'сладкое'
    }
    
    readable_prefs = [pref_names.get(pref, pref) for pref in preferences]
    
    await query.edit_message_text(
        f"✅ Вкусовые предпочтения сохранены!\n\n"
        f"Выбранные предпочтения: {', '.join(readable_prefs) if preferences else 'не указаны'}",
        reply_markup=keyboard_manager.get_settings_menu_keyboard()
    )

async def debug_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Команда для отладки - показывает техническую информацию о пользователе и системе"""
    user_id = update.effective_user.id
    
    # Собираем информацию для отладки
    debug_info = []
    
    # 1. Информация о пользователе
    debug_info.append(f"👤 *User ID:* `{user_id}`")
    
    # 2. Текущие настройки пользователя
    settings = user_manager.get_user_settings(user_id)
    
    debug_info.append(f"⚙️ *Уровень готовки:* `{settings.get('cooking_level', 'не указан')}`")
    
    goals = settings.get('goals', [])
    debug_info.append(f"🎯 *Цели:* `{', '.join(goals) if goals else 'нет'}`")
    
    equipment = settings.get('equipment', [])
    debug_info.append(f"🍳 *Оборудование:* `{len(equipment)} шт`")
    if equipment:
        debug_info.append(f"   📋 `{', '.join(equipment)}`")
    
    # 3. Диетические ограничения
    dietary = settings.get('dietary_restrictions', {})
    total_exclusions = sum(len(items) for items in dietary.values())
    manual_exclusions = len(settings.get('excluded_products', []))
    debug_info.append(f"🚫 *Исключений:* `{total_exclusions + manual_exclusions}`")
    
    # Детали по категориям
    for category, items in dietary.items():
        if items:
            debug_info.append(f"   • {category}: `{len(items)}`")
    
    # 4. Состояние пользователя
    user_state = user_manager.get_user_state(user_id)
    debug_info.append(f"📱 *Состояние:* `{user_state}`")
    
    # 5. Временные данные
    temp_data = user_manager.get_temp_data(user_id, 'current_dietary_category', 'нет')
    debug_info.append(f"📝 *Текущая категория:* `{temp_data}`")
    
    # 6. Информация о базе данных
    try:
        import sqlite3
        from config import DATABASE_PATH
        
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        # Общее количество пользователей
        cursor.execute("SELECT COUNT(*) FROM user_settings")
        total_users = cursor.fetchone()[0]
        debug_info.append(f"📊 *Всего пользователей в БД:* `{total_users}`")
        
        # Проверяем текущего пользователя в БД
        cursor.execute("SELECT cooking_level, updated_at FROM user_settings WHERE user_id = ?", (user_id,))
        user_data = cursor.fetchone()
        
        if user_data:
            cooking_level, updated_at = user_data
            debug_info.append(f"💾 *В БД:* уровень `{cooking_level}`, обновлено `{updated_at}`")
        else:
            debug_info.append(f"💾 *В БД:* пользователь не найден (используются настройки по умолчанию)")
        
        conn.close()
        
    except Exception as e:
        debug_info.append(f"❌ *Ошибка БД:* `{str(e)[:50]}...`")
    
    # 7. Информация о системе
    import sys
    import platform
    debug_info.append(f"🐍 *Python:* `{sys.version.split()[0]}`")
    debug_info.append(f"💻 *Платформа:* `{platform.platform()}`")
    
    # 8. Проверка конфигурации
    try:
        from config import TELEGRAM_BOT_TOKEN, YANDEX_API_KEY, FOLDER_ID
        
        config_status = []
        if TELEGRAM_BOT_TOKEN:
            config_status.append("✅ Токен бота")
        else:
            config_status.append("❌ Токен бота")
            
        if YANDEX_API_KEY:
            config_status.append("✅ API ключ Yandex")
        else:
            config_status.append("❌ API ключ Yandex")
            
        if FOLDER_ID:
            config_status.append("✅ Folder ID")
        else:
            config_status.append("❌ Folder ID")
            
        debug_info.append(f"⚙️ *Конфигурация:* " + ", ".join(config_status))
        
    except Exception as e:
        debug_info.append(f"⚙️ *Конфигурация:* ошибка загрузки: `{str(e)[:50]}...`")
    
    # 9. Проверка GPT API (быстрая проверка)
    try:
        from gpt_integration import gpt_service
        if hasattr(gpt_service, 'test_connection'):
            api_ok = gpt_service.test_connection()
            debug_info.append(f"🤖 *GPT API:* `{'✅ доступен' if api_ok else '❌ недоступен'}`")
        else:
            debug_info.append(f"🤖 *GPT API:* не удалось проверить")
    except Exception as e:
        debug_info.append(f"🤖 *GPT API:* ошибка: `{str(e)[:50]}...`")
    
    # Формируем финальное сообщение
    response = "🛠 *Информация для отладки*\n\n" + "\n".join(debug_info)
    
    # Добавляем инструкцию по сбору логов
    response += "\n\n📋 *Для сбора логов:*"
    response += "\n1. Включите DEBUG логирование в конфигурации"
    response += "\n2. Проверьте файл `logs/errors.log`"
    response += "\n3. Используйте `/test` для проверки callback"
    
    await update.message.reply_text(response, parse_mode='Markdown')


async def test_button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик тестовых кнопок - ДОЛЖЕН БЫТЬ ПЕРЕД handle_callback_query"""
    query = update.callback_query
    await query.answer()
    
    if query.data == "test_button_1":
        await query.edit_message_text("✅ Тестовая кнопка 1 нажата!")
    elif query.data == "test_button_2":
        await query.edit_message_text("✅ Тестовая кнопка 2 нажата!")    

# ДОБАВЛЯЕМ ТЕСТОВУЮ КОМАНДУ ДЛЯ ПРОВЕРКИ CALLBACK
async def test_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Тестовая команда для проверки работы callback"""
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    
    keyboard = [
        [InlineKeyboardButton("Тест кнопка 1", callback_data="test_button_1")],
        [InlineKeyboardButton("Тест кнопка 2", callback_data="test_button_2")]
    ]
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "Тестирование callback запросов. Нажмите кнопку:",
        reply_markup=reply_markup
    )

async def test_button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик тестовых кнопок"""
    query = update.callback_query
    await query.answer()
    
    if query.data == "test_button_1":
        await query.edit_message_text("✅ Тестовая кнопка 1 нажата!")
    elif query.data == "test_button_2":
        await query.edit_message_text("✅ Тестовая кнопка 2 нажата!")


async def debug_ration(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Отладочная команда для проверки генерации рациона"""
    user_id = update.effective_user.id
    user_settings = user_manager.get_user_settings(user_id)
    
    # Показываем настройки пользователя
    debug_text = f"👤 User ID: {user_id}\n"
    
    # Собираем информацию о настройках
    debug_text += f"⚙️ Уровень готовки: {user_settings.get('cooking_level', 'не указан')}\n"
    
    goals = user_settings.get('goals', [])
    debug_text += f"🎯 Цели: {', '.join(goals) if goals else 'нет'}\n"
    
    equipment = user_settings.get('equipment', [])
    debug_text += f"🍳 Оборудование: {len(equipment)} шт\n"
    
    # Собираем все исключения
    dietary = user_settings.get('dietary_restrictions', {})
    total_exclusions = 0
    for category, items in dietary.items():
        total_exclusions += len(items)
    
    manual_exclusions = len(user_settings.get('excluded_products', []))
    debug_text += f"🚫 Исключений: {total_exclusions + manual_exclusions}\n\n"
    
    # Пробуем сгенерировать рацион
    await update.message.reply_text("⏳ Тестирую генерацию рациона...")
    
    try:
        ration = gpt_service.generate_daily_ration(user_settings)
        
        if ration:
            debug_text += f"✅ GPT вернул ответ длиной {len(ration)} символов\n"
            
            if len(ration) > 100:
                # Показываем начало и конец
                debug_text += f"\nПервые 500 символов:\n{ration[:500]}..."
                debug_text += f"\n\nПоследние 200 символов:\n...{ration[-200:] if len(ration) > 200 else ration}"
            else:
                debug_text += f"\nОтвет:\n{ration}"
                
            # Проверяем наличие ошибок
            if "❌" in ration:
                debug_text += "\n\n⚠️ В ответе обнаружена ошибка!"
            elif "Ошибка" in ration:
                debug_text += "\n\n⚠️ В ответе обнаружена ошибка!"
        else:
            debug_text += "❌ GPT вернул пустой ответ"
            
    except Exception as e:
        debug_text += f"❌ Ошибка при генерации: {str(e)[:200]}"
        import traceback
        debug_text += f"\n\nДетали:\n{traceback.format_exc()[:300]}"
    
    # Отправляем отладочную информацию
    await update.message.reply_text(f"```\n{debug_text}\n```", parse_mode='Markdown')
    
    # Также отправляем тестовый запрос к GPT
    try:
        test_result = gpt_service.test_connection()
        await update.message.reply_text(
            f"📡 Тест подключения к GPT API: {'✅ Успешно' if test_result else '❌ Неудачно'}"
        )
    except Exception as e:
        await update.message.reply_text(f"📡 Ошибка теста подключения: {str(e)[:100]}")

async def clear_cache(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Очистка временных данных пользователя"""
    user_id = update.effective_user.id
    user_manager.clear_user_state(user_id)
    user_manager.clear_temp_data(user_id)
    
    await update.message.reply_text(
        "✅ Временные данные очищены!\n"
        "Состояние сброшено в главное меню.",
        reply_markup=keyboard_manager.get_main_menu_keyboard()
    )

def main() -> None:
    #PROXY = "socks5://213.165.58.8:1080"   # ваш прокси
    application = Application.builder().token(BOT_TOKEN).build()

    
    # Регистрируем обработчики
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("settings", open_settings_menu))
    application.add_handler(CommandHandler("test", test_command))  # Тестовая команда
    # В main() добавьте обработчик:
    application.add_handler(CommandHandler("debug", debug_command))
    application.add_handler(CommandHandler("debug_ration", debug_ration))
    application.add_handler(CommandHandler("clear_cache", clear_cache))


    
    # Обработчик тестовых callback (должен быть перед общим)
    application.add_handler(CallbackQueryHandler(test_button_callback, pattern="^test_button"))
    
    # Основной обработчик callback
    application.add_handler(CallbackQueryHandler(handle_callback_query))
    
    # Обработчик текстовых сообщений
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    logger.info("Запуск Telegram-бота...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
