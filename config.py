"""
Файл конфигурации приложения
Содержит основные настройки, пути к файлам и константы
"""
import os
from dotenv import load_dotenv

# Загружаем переменные окружения из файла .env
load_dotenv()

# Токены и ключи для API
TELEGRAM_BOT_TOKEN = os.getenv("BOT_TOKEN")  # Токен бота от @BotFather
YANDEX_API_KEY = os.getenv("YANDEX_API_KEY")  # API-ключ для Yandex Cloud
FOLDER_ID = os.getenv("FOLDER_ID")            # ID каталога в Yandex Cloud

# Проверяем наличие обязательных переменных
if not all([TELEGRAM_BOT_TOKEN, YANDEX_API_KEY, FOLDER_ID]):
    raise ValueError("Отсутствуют обязательные переменные окружения в .env файле")

# Пути к файлам
DATABASE_PATH = "users.db"  # Путь к файлу базы данных SQLite

# Конфигурация GPT
GPT_MODEL_URI = f"gpt://{FOLDER_ID}/yandexgpt-lite"  # URI модели Yandex GPT
GPT_MAX_TOKENS = 2000       # Максимальное количество токенов в ответе
GPT_TEMPERATURE = 0.3       # Снижено для более стабильного формата

# Сообщения бота
HELLO_MESSAGE = (
    "🍽️ Привет! Я — ваш персональный кулинарный ассистент.\n\n"
    "Я могу:\n"
    "• Предложить рецепты по доступным продуктам\n"
    "• Учитывать ваши диетические ограничения\n"
    "• Учитывать уровень кулинарии\n"
    "• Учитывать оборудование на кухне\n\n"
    "Нажмите /settings чтобы настроить свои предпочтения!"
)

ERROR_MESSAGES = {
    'api_error': "❌ Ошибка при обращении к сервису. Попробуйте позже.",
    'format_error': "❌ Неверный формат ответа от API. Попробуйте снова.",
    'unknown_error': "❌ Произошла неизвестная ошибка. Попробуйте снова."
}

# Ограничения
MAX_EXCLUSIONS = 50  # Максимальное количество исключаемых продуктов
MAX_EQUIPMENT_ITEMS = 20  # Максимальное количество единиц оборудования
MAX_MANUAL_EQUIPMENT = 10  # Максимальное количество оборудования при ручном вводе