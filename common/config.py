"""
Конфигурация приложения.
"""

import os
from pathlib import Path

# Базовая директория проекта
BASE_DIR = Path(__file__).parent.parent

# Путь к папке с данными
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# URI базы данных SQLite
DATABASE_PATH = DATA_DIR / "database.db"
SQLALCHEMY_DATABASE_URI = f"sqlite:///{DATABASE_PATH}"

# Секретный ключ
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production-2024")

# Настройки
SQLALCHEMY_TRACK_MODIFICATIONS = False

# Настройки для загрузки изображений (на будущее)
UPLOAD_FOLDER = DATA_DIR / "uploads"
UPLOAD_FOLDER.mkdir(exist_ok=True)
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB