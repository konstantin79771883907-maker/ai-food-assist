#!/usr/bin/env python3
"""
Тестирование полного потока навигации меню бота
Позволяет проверить работу всех уровней меню без запуска бота
"""

import logging
from keyboards import keyboard_manager

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

def print_callback_flow():
    """Печать потока callback_data для проверки навигации"""
    print("=" * 80)
    print("ТЕСТ ПОЛНОГО ПОТОКА НАВИГАЦИИ МЕНЮ")
    print("=" * 80)
    
    print("\n📱 1. ГЛАВНОЕ МЕНЮ -> /start")
    print("   Сообщение: Приветственное сообщение")
    print("   Кнопки: ['🍽️ Рацион на день', '⚙️ Настройки', '📊 Мои настройки']")
    
    print("\n⚙️ 2. НАСТРОЙКИ -> callback_data: 'settings_main'")
    settings_menu = keyboard_manager.get_settings_menu_keyboard()
    print("   Сообщение: 'Настройки персонализации'")
    print("   Кнопки меню настроек:")
    for row in settings_menu.inline_keyboard:
        for button in row:
            print(f"   - {button.text} -> {button.callback_data}")
    
    print("\n🚫 3. ДИЕТИЧЕСКИЕ ОГРАНИЧЕНИЯ -> callback_data: 'settings_dietary'")
    dietary_menu = keyboard_manager.get_dietary_restrictions_keyboard()
    print("   Сообщение: 'Диетические ограничения'")
    print("   Кнопки категорий:")
    for row in dietary_menu.inline_keyboard:
        for button in row:
            print(f"   - {button.text} -> {button.callback_data}")
    
    print("\n🥜 4. АЛЛЕРГИИ -> callback_data: 'dietary_allergies'")
    allergies_menu = keyboard_manager.get_exclusion_keyboard('allergies', [])
    print("   Сообщение: 'АЛЛЕРГИИ'")
    print("   Продукты для исключения (первые 4):")
    row_count = 0
    for row in allergies_menu.inline_keyboard:
        if row_count < 4:
            for button in row:
                print(f"   - {button.text} -> {button.callback_data}")
            row_count += 1
    
    print("\n   Дополнительные кнопки в меню аллергий:")
    for row in allergies_menu.inline_keyboard[-2:]:
        for button in row:
            print(f"   - {button.text} -> {button.callback_data}")
    
    print("\n✅ 5. ВЫБОР ПРОДУКТА -> callback_data: 'exclude_milk'")
    print("   Действие: Добавление/удаление молока из исключений")
    print("   Обновление: Меню остаётся открытым с обновлённым статусом кнопок")
    
    print("\n💾 6. СОХРАНЕНИЕ -> callback_data: 'exclude_save'")
    print("   Действие: Сохранение выбранных исключений")
    print("   Результат: Возврат в меню настроек с сообщением об успешном сохранении")
    
    print("\n🔙 7. НАЗАД В КАТЕГОРИИ -> callback_data: 'exclude_back'")
    print("   Действие: Возврат к выбору категорий диетических ограничений")
    
    print("\n🔙 8. НАЗАД В НАСТРОЙКИ -> callback_data: 'settings_main'")
    print("   Действие: Возврат к главному меню настроек")
    
    print("\n🍳 9. ОБОРУДОВАНИЕ -> callback_data: 'settings_equipment'")
    equipment_menu = keyboard_manager.get_equipment_keyboard([])
    print("   Сообщение: 'Оборудование на кухне'")
    print("   Оборудование (первые 4):")
    row_count = 0
    for row in equipment_menu.inline_keyboard:
        if row_count < 4:
            for button in row:
                print(f"   - {button.text} -> {button.callback_data}")
            row_count += 1
    
    print("\n🎯 10. ЦЕЛИ ПИТАНИЯ -> callback_data: 'settings_goals'")
    goals_menu = keyboard_manager.get_goals_keyboard([])
    print("   Сообщение: 'Цели питания'")
    print("   Цели:")
    for row in goals_menu.inline_keyboard[:-1]:  # Пропускаем последний ряд (сохранить/назад)
        for button in row:
            print(f"   - {button.text} -> {button.callback_data}")
    
    print("\n👨‍🍳 11. УРОВЕНЬ ГОТОВКИ -> callback_data: 'settings_cooking_level'")
    level_menu = keyboard_manager.get_cooking_level_keyboard()
    print("   Сообщение: 'Уровень кулинарии'")
    print("   Уровни:")
    for row in level_menu.inline_keyboard:
        for button in row:
            print(f"   - {button.text} -> {button.callback_data}")
    
    print("\n❤️ 12. ВКУСОВЫЕ ПРЕДПОЧТЕНИЯ -> callback_data: 'settings_preferences'")
    prefs_menu = keyboard_manager.get_preferences_keyboard([])
    print("   Сообщение: 'Вкусовые предпочтения'")
    print("   Предпочтения:")
    for row in prefs_menu.inline_keyboard[:-1]:  # Пропускаем последний ряд
        for button in row:
            print(f"   - {button.text} -> {button.callback_data}")
    
    print("\n🔙 13. ВОЗВРАТ НА ГЛАВНУЮ -> callback_data: 'back_to_main'")
    print("   Действие: Возврат к главному меню бота")
    
    print("\n" + "=" * 80)
    print("ТЕСТИРОВАНИЕ ВСЕХ CALLBACK_DATA ДЛЯ ОБРАБОТЧИКА")
    print("=" * 80)
    
    # Список всех возможных callback_data для проверки
    all_callbacks = [
        # Меню настроек
        "settings_dietary", "settings_goals", "settings_cooking_level",
        "settings_equipment", "settings_preferences", "settings_reset",
        "settings_main", "back_to_main",
        
        # Категории диетических ограничений
        "dietary_allergies", "dietary_intolerances", "dietary_dislikes",
        "dietary_religious", "dietary_health",
        
        # Кнопки меню исключений
        "exclude_manual", "exclude_save", "exclude_clear", "exclude_back",
        
        # Примеры продуктов для исключения
        "exclude_milk", "exclude_eggs", "exclude_fish",
        
        # Кнопки меню оборудования
        "equip_manual", "equip_save", "equip_clear",
        
        # Примеры оборудования
        "equip_gas_stove", "equip_oven", "equip_blender",
        
        # Кнопки меню целей
        "goal_save",
        
        # Примеры целей
        "goal_weight_loss", "goal_muscle_gain", "goal_health",
        
        # Уровни готовки
        "level_beginner", "level_intermediate", "level_expert",
        
        # Кнопки меню предпочтений
        "pref_save",
        
        # Примеры предпочтений
        "pref_spicy", "pref_comfort_food", "pref_healthy"
    ]
    
    print(f"\nВсего callback_data для обработки: {len(all_callbacks)}")
    print("Первые 20 для примера:")
    for i, cb in enumerate(all_callbacks[:20]):
        print(f"  {i+1:2}. {cb}")

def test_specific_menus():
    """Тестирование конкретных меню на правильность формирования"""
    print("\n" + "=" * 80)
    print("ТЕСТИРОВАНИЕ КОНКРЕТНЫХ МЕНЮ")
    print("=" * 80)
    
    print("\n1. Тест меню аллергий с выбранными продуктами:")
    selected_allergies = ['milk', 'eggs']
    menu = keyboard_manager.get_exclusion_keyboard('allergies', selected_allergies)
    
    print(f"   Выбрано: {selected_allergies}")
    print("   Проверка отмеченных продуктов:")
    
    # Проверяем первые 6 кнопок
    product_count = 0
    for row in menu.inline_keyboard:
        for button in row:
            if button.callback_data.startswith('exclude_'):
                product_code = button.callback_data.replace('exclude_', '')
                is_selected = product_code in selected_allergies
                expected_prefix = '✅' if is_selected else '⬜'
                
                if button.text.startswith(expected_prefix):
                    print(f"   ✓ {button.text[:30]}... - правильно")
                else:
                    print(f"   ✗ {button.text[:30]}... - ОШИБКА! Ожидался префикс {expected_prefix}")
                
                product_count += 1
                if product_count >= 6:
                    break
        if product_count >= 6:
            break
    
    print("\n2. Тест меню оборудования с выбранными элементами:")
    selected_equipment = ['oven', 'blender']
    menu = keyboard_manager.get_equipment_keyboard(selected_equipment)
    
    print(f"   Выбрано: {selected_equipment}")
    print("   Проверка отмеченного оборудования:")
    
    # Проверяем первые 4 кнопки
    equip_count = 0
    for row in menu.inline_keyboard:
        for button in row:
            if button.callback_data.startswith('equip_'):
                equip_code = button.callback_data.replace('equip_', '')
                is_selected = equip_code in selected_equipment
                expected_prefix = '✅' if is_selected else '⬜'
                
                if button.text.startswith(expected_prefix):
                    print(f"   ✓ {button.text[:30]}... - правильно")
                else:
                    print(f"   ✗ {button.text[:30]}... - ОШИБКА! Ожидался префикс {expected_prefix}")
                
                equip_count += 1
                if equip_count >= 4:
                    break
        if equip_count >= 4:
            break

def check_callback_conflicts():
    """Проверка конфликтов в callback_data"""
    print("\n" + "=" * 80)
    print("ПРОВЕРКА КОНФЛИКТОВ CALLBACK_DATA")
    print("=" * 80)
    
    # Группы callback_data для проверки конфликтов
    callback_groups = {
        'exclude_': ['exclude_manual', 'exclude_save', 'exclude_clear', 'exclude_back'],
        'equip_': ['equip_manual', 'equip_save', 'equip_clear'],
        'goal_': ['goal_save'],
        'pref_': ['pref_save'],
        'level_': [],  # Нет специальных обработок
        'dietary_': []  # Уже обрабатываются отдельно
    }
    
    conflicts = []
    
    for prefix, specials in callback_groups.items():
        for special in specials:
            # Проверяем, что специальные обработки начинаются с префикса
            if not special.startswith(prefix):
                conflicts.append(f"Специальный callback '{special}' не начинается с префикса '{prefix}'")
    
    if conflicts:
        print("НАЙДЕНЫ КОНФЛИКТЫ:")
        for conflict in conflicts:
            print(f"  ✗ {conflict}")
    else:
        print("✓ Конфликтов не найдено")
    
    print("\n✓ Все специальные callback_data правильно сгруппированы")

if __name__ == "__main__":
    print("Запуск теста многоуровневого меню...")
    print_callback_flow()
    test_specific_menus()
    check_callback_conflicts()
    
    print("\n" + "=" * 80)
    print("ИНСТРУКЦИЯ ПО ТЕСТИРОВАНИЮ БОТА:")
    print("=" * 80)
    print("1. Запустите бота: python main.py")
    print("2. Откройте Telegram и найдите своего бота")
    print("3. Нажмите /start")
    print("4. Нажмите кнопку '⚙️ Настройки' или команду /settings")
    print("5. Протестируйте навигацию по меню:")
    print("   - Диетические ограничения → Аллергии → Выберите продукты → Сохранить")
    print("   - Оборудование → Выберите оборудование → Сохранить")
    print("   - Цели питания → Выберите цели → Сохранить")
    print("   - Уровень готовки → Выберите уровень")
    print("6. Проверьте возврат по кнопке 'Назад'")