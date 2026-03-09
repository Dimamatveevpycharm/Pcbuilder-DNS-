"""
Инициализация базы данных.
Единая точка доступа для Admin Panel и Web App.
"""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker, scoped_session
from flask_sqlalchemy import SQLAlchemy

from common.config import SQLALCHEMY_DATABASE_URI

# Базовый класс для моделей
Base = declarative_base()

# Объект SQLAlchemy для Flask
db = SQLAlchemy()

# Движок SQLAlchemy
engine = create_engine(
    SQLALCHEMY_DATABASE_URI,
    connect_args={"check_same_thread": False},
    echo=False,
    pool_pre_ping=True
)


# Включаем поддержку внешних ключей для SQLite
@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


# Фабрика сессий для Admin Panel (без Flask контекста)
SessionLocal = scoped_session(
    sessionmaker(autocommit=False, autoflush=False, bind=engine)
)


def init_db() -> None:
    """Инициализация базы данных — создание всех таблиц."""
    from common import models  # noqa: F401
    Base.metadata.create_all(bind=engine)

    # Создаём начальные данные
    _create_initial_data()
    print("✓ База данных инициализирована")


def _create_initial_data():
    """Создание начальных данных (админ, категории)."""
    from common.models import User, Category
    from werkzeug.security import generate_password_hash

    session = SessionLocal()
    try:
        # Создаём админа если его нет
        admin = session.query(User).filter_by(username="admin").first()
        if not admin:
            admin = User(
                username="admin",
                email="admin@pcbuilder.local",
                password_hash=generate_password_hash("admin"),
                role="admin",
                is_active_user=True  # ✅ Исправлено
            )
            session.add(admin)

        # Создаём категории если их нет
        categories_data = [
            ("CPU", "Процессоры", 1),
            ("Motherboard", "Материнские платы", 2),
            ("RAM", "Оперативная память", 3),
            ("GPU", "Видеокарты", 4),
            ("SSD", "SSD накопители", 5),
            ("HDD", "HDD накопители", 6),
            ("PSU", "Блоки питания", 7),
            ("Case", "Корпуса", 8),
            ("Cooler", "Охлаждение", 9),
            ("Fan", "Вентиляторы", 10),
        ]

        for code, name, sort_order in categories_data:
            cat = session.query(Category).filter_by(code=code).first()
            if not cat:
                cat = Category(code=code, name=name, sort_order=sort_order)
                session.add(cat)

        session.commit()
    except Exception as e:
        session.rollback()
        print(f"Ошибка создания начальных данных: {e}")
    finally:
        session.close()


def get_session():
    """Получить сессию для Admin Panel."""
    return SessionLocal()