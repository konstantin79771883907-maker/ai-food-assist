import logging
from keyboards import keyboard_manager

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

def test_keyboards():
    print("=== ТЕСТИРОВАНИЕ КЛАВИАТУР ===")
    
    # Тест 1: Главное меню
    print("\n1. Главное меню:")
    main_menu = keyboard_manager.get_main_menu_keyboard()
    print(f"   Главное меню создано: {main_menu}")
    
    # Тест 2: Меню настроек
    print("\n2. Меню настроек:")
    settings_menu = keyboard_manager.get_settings_menu_keyboard()
    print(f"   Меню настроек создано")
    
    # Тест 3: Диетические ограничения
    print("\n3. Диетические ограничения:")
    dietary_menu = keyboard_manager.get_dietary_restrictions_keyboard()
    print(f"   Меню диетических ограничений создано")
    
    # Проверим кнопки
    print("\n4. Проверка кнопок:")
    
    # Создаем клавиатуру категорий
    keyboard = keyboard_manager.get_dietary_restrictions_keyboard()
    
    print("   Кнопки в меню диетических ограничений:")
    for row in keyboard.inline_keyboard:
        for button in row:
            print(f"   - {button.text}: callback_data='{button.callback_data}'")
    
    # Тест 5: Клавиатура для категории аллергии
    print("\n5. Клавиатура для категории 'allergies':")
    try:
        allergies_kb = keyboard_manager.get_exclusion_keyboard('allergies', [])
        print(f"   Клавиатура аллергий создана успешно!")
        
        print("\n   Кнопки в категории аллергии:")
        for row in allergies_kb.inline_keyboard:
            for button in row:
                print(f"   - {button.text}: callback_data='{button.callback_data}'")
    except AttributeError as e:
        print(f"   ОШИБКА: {e}")
        print("   Метод get_exclusion_keyboard не найден!")
    
    # Тест 6: Проверка продуктов по категориям
    print("\n6. Продукты по категориям:")
    for category in ['allergies', 'intolerances', 'dislikes', 'religious', 'health']:
        products = keyboard_manager.EXCLUSION_PRODUCTS.get(category, [])
        print(f"   {category}: {len(products)} продуктов")
        for name, code in products[:3]:  # Покажем первые 3
            print(f"     - {name} ({code})")

if __name__ == "__main__":
    test_keyboards()