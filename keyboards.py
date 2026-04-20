from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup
from typing import List, Tuple

class KeyboardManager:
    # Продукты для исключения по категориям
    EXCLUSION_PRODUCTS = {
        'allergies': [
            ("🥛 Молоко", "milk"),
            ("🥚 Яйца", "eggs"),
            ("🐟 Рыба", "fish"),
            ("🦐 Морепродукты", "seafood"),
            ("🥜 Орехи", "nuts"),
            ("🥜 Арахис", "peanuts"),
            ("🌱 Соя", "soy"),
            ("🌾 Пшеница", "wheat"),
            ("🌾 Глютен", "gluten"),
            ("🍯 Мед", "honey"),
            ("🌱 Кунжут", "sesame")
        ],
        'intolerances': [
            ("🥛 Лактоза", "lactose"),
            ("🌾 Глютен", "gluten"),
            ("🍯 Фруктоза", "fructose"),
            ("🥛 Казеин", "casein"),
            ("🥛 Сывороточный белок", "whey")
        ],
        'dislikes': [
            ("🌿 Кинза", "cilantro"),
            ("🧅 Лук", "onion"),
            ("🧄 Чеснок", "garlic"),
            ("🍆 Баклажаны", "eggplant"),
            ("🍄 Грибы", "mushrooms"),
            ("🍅 Помидоры", "tomatoes"),
            ("🥬 Сельдерей", "celery"),
            ("🌿 Петрушка", "parsley")
        ],
        'religious': [
            ("🐷 Свинина", "pork"),
            ("🐄 Говядина", "beef"),
            ("🍷 Алкоголь", "alcohol"),
            ("🍖 Сало", "lard"),
            ("🍖 Свиное сало", "pork_lard")
        ],
        'health': [
            ("🍯 Сахар", "sugar"),
            ("🧂 Соль", "salt"),
            ("🥩 Жир", "fat"),
            ("☕ Кофеин", "caffeine"),
            ("🍞 Быстрые углеводы", "fast_carbs"),
            ("🌭 Консерванты", "preservatives"),
            ("🌭 Искусственные красители", "food_coloring")
        ]
    }
    
    @staticmethod
    def get_main_menu_keyboard() -> ReplyKeyboardMarkup:
        keyboard = [
            ["🍽️ Рацион на день"],
            ["⚙️ Настройки"],
            ["📊 Мои настройки"]
        ]
        
        return ReplyKeyboardMarkup(
            keyboard=keyboard,
            resize_keyboard=True,
            one_time_keyboard=False
        )
    
    @staticmethod
    def get_settings_menu_keyboard() -> InlineKeyboardMarkup:
        keyboard = [
            [
                InlineKeyboardButton("🚫 Диетические ограничения", callback_data="settings_dietary"),
                InlineKeyboardButton("🎯 Цели питания", callback_data="settings_goals")
            ],
            [
                InlineKeyboardButton("👨‍🍳 Уровень готовки", callback_data="settings_cooking_level"),
                InlineKeyboardButton("🍳 Оборудование", callback_data="settings_equipment")
            ],
            [
                InlineKeyboardButton("❤️ Вкусовые предпочтения", callback_data="settings_preferences"),
                InlineKeyboardButton("🗑️ Сбросить всё", callback_data="settings_reset")
            ],
            [
                InlineKeyboardButton("🔙 Назад", callback_data="back_to_main")
            ]
        ]
        
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def get_dietary_restrictions_keyboard() -> InlineKeyboardMarkup:
        keyboard = [
            [
                InlineKeyboardButton("🥜 Аллергии", callback_data="dietary_allergies"),
                InlineKeyboardButton("🤢 Непереносимости", callback_data="dietary_intolerances")
            ],
            [
                InlineKeyboardButton("❌ Нелюбимые продукты", callback_data="dietary_dislikes"),
                InlineKeyboardButton("☪️ Религиозные", callback_data="dietary_religious")
            ],
            [
                InlineKeyboardButton("🏥 По здоровью", callback_data="dietary_health"),
                InlineKeyboardButton("🔙 Назад", callback_data="settings_main")
            ]
        ]
        
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def get_exclusion_keyboard(category: str, selected_exclusions: List[str]) -> InlineKeyboardMarkup:
        """
        Клавиатура для выбора продуктов исключения по категории
        
        Args:
            category: категория продуктов (allergies, intolerances, etc.)
            selected_exclusions: список уже выбранных продуктов
        """
        # Получаем продукты для конкретной категории
        products = KeyboardManager.EXCLUSION_PRODUCTS.get(category, [])
        
        keyboard = []
        
        # Создаем кнопки для каждого продукта (по 2 в ряд)
        for i in range(0, len(products), 2):
            row = []
            for j in range(i, min(i + 2, len(products))):
                name, code = products[j]
                # Проверяем, выбран ли продукт
                is_selected = code in selected_exclusions
                status = "✅" if is_selected else "⬜"
                # Создаем кнопку с callback_data в формате "exclude_код_продукта"
                button = InlineKeyboardButton(
                    f"{status} {name}", 
                    callback_data=f"exclude_{code}"
                )
                row.append(button)
            keyboard.append(row)
        
        # Добавляем дополнительные кнопки
        keyboard.extend([
            [
                InlineKeyboardButton("➕ Ввести вручную", callback_data="exclude_manual"),
                InlineKeyboardButton("🗑️ Очистить всё", callback_data="exclude_clear")
            ],
            [
                InlineKeyboardButton("💾 Сохранить", callback_data="exclude_save"),
                InlineKeyboardButton("🔙 Назад", callback_data="exclude_back")
            ]
        ])
        
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def get_cooking_level_keyboard() -> InlineKeyboardMarkup:
        keyboard = [
            [
                InlineKeyboardButton("👶 Новичок", callback_data="level_beginner"),
                InlineKeyboardButton("👨‍🍳 Средний", callback_data="level_intermediate")
            ],
            [
                InlineKeyboardButton("👨‍🍳‍♂️ Профессионал", callback_data="level_expert"),
                InlineKeyboardButton("🔙 Назад", callback_data="settings_main")
            ]
        ]
        
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def get_equipment_keyboard(selected_equipment: List[str]) -> InlineKeyboardMarkup:
        equipment_options = [
            ("🔥 Газовая плита", "gas_stove"),
            ("🔥 Электроплита", "electric_stove"),
            ("🍞 Духовка", "oven"),
            ("💨 Микроволновка", "microwave"),
            ("🍳 Сковорода", "pan"),
            ("🥄 Кастрюля", "pot"),
            ("🥄 Медленная варка", "slow_cooker"),
            ("💨 Электрофритюрница", "air_fryer"),
            ("🌀 Блендер", "blender"),
            ("🔪 Мясорубка", "meat_grinder"),
            ("🧺 Пароварка", "steamer"),
            ("🥄 Щипцы", "tongs")
        ]
        
        keyboard = []
        
        for i in range(0, len(equipment_options), 2):
            row = []
            for j in range(i, min(i + 2, len(equipment_options))):
                name, code = equipment_options[j]
                status = "✅" if code in selected_equipment else "⬜"
                button = InlineKeyboardButton(f"{status} {name}", callback_data=f"equip_{code}")
                row.append(button)
            keyboard.append(row)
        
        keyboard.extend([
            [
                InlineKeyboardButton("➕ Ввести вручную", callback_data="equip_manual"),
                InlineKeyboardButton("🗑️ Очистить всё", callback_data="equip_clear")
            ],
            [
                InlineKeyboardButton("💾 Сохранить", callback_data="equip_save"),
                InlineKeyboardButton("🔙 Назад", callback_data="settings_main")
            ]
        ])
        
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def get_goals_keyboard(selected_goals: List[str]) -> InlineKeyboardMarkup:
        goals_options = [
            ("📉 Похудение", "weight_loss"),
            ("📈 Набор мышечной массы", "muscle_gain"),
            ("⚖️ Поддержание веса", "weight_maintenance"),
            ("💪 Здоровье", "health"),
            ("💰 Экономия", "budget"),
            ("⏰ Быстрое приготовление", "quick_meals")
        ]
        
        keyboard = []
        
        for i in range(0, len(goals_options), 2):
            row = []
            for j in range(i, min(i + 2, len(goals_options))):
                name, code = goals_options[j]
                status = "✅" if code in selected_goals else "⬜"
                button = InlineKeyboardButton(f"{status} {name}", callback_data=f"goal_{code}")
                row.append(button)
            keyboard.append(row)
        
        keyboard.extend([
            [
                InlineKeyboardButton("💾 Сохранить", callback_data="goal_save"),
                InlineKeyboardButton("🔙 Назад", callback_data="settings_main")
            ]
        ])
        
        return InlineKeyboardMarkup(keyboard)
    
    @staticmethod
    def get_preferences_keyboard(selected_preferences: List[str]) -> InlineKeyboardMarkup:
        preferences_options = [
            ("🌶️ Острое", "spicy"),
            ("🏠 Домашняя еда", "comfort_food"),
            ("⏱️ Быстрое", "quick"),
            ("🥗 Здоровое", "healthy"),
            ("🍔 Необычное", "exotic"),
            ("🍰 Сладкое", "sweet")
        ]
        
        keyboard = []
        
        for i in range(0, len(preferences_options), 2):
            row = []
            for j in range(i, min(i + 2, len(preferences_options))):
                name, code = preferences_options[j]
                status = "✅" if code in selected_preferences else "⬜"
                button = InlineKeyboardButton(f"{status} {name}", callback_data=f"pref_{code}")
                row.append(button)
            keyboard.append(row)
        
        keyboard.extend([
            [
                InlineKeyboardButton("💾 Сохранить", callback_data="pref_save"),
                InlineKeyboardButton("🔙 Назад", callback_data="settings_main")
            ]
        ])
        
        return InlineKeyboardMarkup(keyboard)

# Создаем глобальный экземпляр менеджера клавиатур
keyboard_manager = KeyboardManager()