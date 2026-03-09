"""
Фикстуры pytest для тестирования.
"""

import pytest
import sys
from pathlib import Path

# Добавляем корень проекта в sys.path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from common.database import Base
from common.models import User, Category, Component, Build, BuildItem, Order


@pytest.fixture(scope="function")
def db_session():
    """
    Создаёт временную БД в памяти для каждого теста.
    """
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(engine)

    Session = sessionmaker(bind=engine)
    session = Session()

    # Заполняем тестовыми данными
    _create_test_data(session)

    yield session

    session.close()
    Base.metadata.drop_all(engine)


def _create_test_data(session):
    """Создание тестовых данных."""
    from werkzeug.security import generate_password_hash

    # Пользователь
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash=generate_password_hash("password123"),
        role="user",
        is_active_user=True  # ✅ Исправлено
    )
    session.add(user)

    # Категории
    categories = [
        Category(code="CPU", name="Процессоры", sort_order=1, is_required=True, allow_multiple=False),
        Category(code="Motherboard", name="Материнские платы", sort_order=2, is_required=True, allow_multiple=False),
        Category(code="RAM", name="Оперативная память", sort_order=3, is_required=True, allow_multiple=True,
                 max_quantity=4),
        Category(code="GPU", name="Видеокарты", sort_order=4, is_required=False, allow_multiple=False),
        Category(code="SSD", name="SSD накопители", sort_order=5, is_required=True, allow_multiple=True,
                 max_quantity=4),
        Category(code="PSU", name="Блоки питания", sort_order=6, is_required=True, allow_multiple=False),
        Category(code="Case", name="Корпуса", sort_order=7, is_required=True, allow_multiple=False),
        Category(code="Cooler", name="Охлаждение", sort_order=8, is_required=False, allow_multiple=False),
    ]
    session.add_all(categories)
    session.flush()

    # Компоненты
    components = [
        # CPU
        Component(
            category_id=categories[0].id,
            name="Intel Core i5-12400F",
            brand="Intel",
            price=15000,
            stock=10,
            is_active=True,
            specs={"socket": "LGA1700", "tdp": 65, "cores": 6}
        ),
        Component(
            category_id=categories[0].id,
            name="AMD Ryzen 5 5600X",
            brand="AMD",
            price=18000,
            stock=5,
            is_active=True,
            specs={"socket": "AM4", "tdp": 65, "cores": 6}
        ),
        Component(
            category_id=categories[0].id,
            name="Intel Core i9-13900K",
            brand="Intel",
            price=55000,
            stock=0,
            is_active=True,
            specs={"socket": "LGA1700", "tdp": 253, "cores": 24}
        ),

        # Motherboard
        Component(
            category_id=categories[1].id,
            name="ASUS PRIME B660M-A",
            brand="ASUS",
            price=12000,
            stock=8,
            is_active=True,
            specs={"socket": "LGA1700", "form_factor": "mATX", "ram_type": "DDR4", "ram_slots": 4, "m2_slots": 2}
        ),
        Component(
            category_id=categories[1].id,
            name="MSI B550 TOMAHAWK",
            brand="MSI",
            price=15000,
            stock=6,
            is_active=True,
            specs={"socket": "AM4", "form_factor": "ATX", "ram_type": "DDR4", "ram_slots": 4, "m2_slots": 2}
        ),

        # RAM
        Component(
            category_id=categories[2].id,
            name="Kingston Fury 16GB DDR4",
            brand="Kingston",
            price=4500,
            stock=20,
            is_active=True,
            specs={"type": "DDR4", "capacity_gb": 16, "speed_mhz": 3200, "modules": 2}
        ),
        Component(
            category_id=categories[2].id,
            name="Corsair Vengeance 32GB DDR5",
            brand="Corsair",
            price=12000,
            stock=10,
            is_active=True,
            specs={"type": "DDR5", "capacity_gb": 32, "speed_mhz": 5600, "modules": 2}
        ),

        # GPU
        Component(
            category_id=categories[3].id,
            name="NVIDIA RTX 3060",
            brand="NVIDIA",
            price=35000,
            stock=7,
            is_active=True,
            specs={"tdp": 170, "length_mm": 242}
        ),
        Component(
            category_id=categories[3].id,
            name="AMD RX 6700 XT",
            brand="AMD",
            price=38000,
            stock=4,
            is_active=True,
            specs={"tdp": 230, "length_mm": 267}
        ),

        # SSD
        Component(
            category_id=categories[4].id,
            name="Samsung 970 EVO 500GB",
            brand="Samsung",
            price=6000,
            stock=15,
            is_active=True,
            specs={"interface": "NVMe", "capacity_gb": 500, "form_factor": "M.2"}
        ),
        Component(
            category_id=categories[4].id,
            name="Kingston A2000 1TB",
            brand="Kingston",
            price=8000,
            stock=10,
            is_active=True,
            specs={"interface": "NVMe", "capacity_gb": 1000, "form_factor": "M.2"}
        ),

        # PSU
        Component(
            category_id=categories[5].id,
            name="Corsair RM650",
            brand="Corsair",
            price=8000,
            stock=12,
            is_active=True,
            specs={"wattage": 650, "efficiency": "80+ Gold"}
        ),
        Component(
            category_id=categories[5].id,
            name="be quiet! 750W",
            brand="be quiet!",
            price=10000,
            stock=8,
            is_active=True,
            specs={"wattage": 750, "efficiency": "80+ Gold"}
        ),

        # Case
        Component(
            category_id=categories[6].id,
            name="NZXT H510",
            brand="NZXT",
            price=7000,
            stock=5,
            is_active=True,
            specs={"form_factor": ["ATX", "mATX", "ITX"], "max_gpu_length": 381, "max_cooler_height": 165}
        ),

        # Cooler
        Component(
            category_id=categories[7].id,
            name="Deepcool AK400",
            brand="Deepcool",
            price=2500,
            stock=20,
            is_active=True,
            specs={"socket": ["LGA1700", "AM4"], "height_mm": 155, "tdp_rating": 220}
        ),
    ]
    session.add_all(components)
    session.commit()


@pytest.fixture
def test_user(db_session):
    """Получить тестового пользователя."""
    return db_session.query(User).filter_by(username="testuser").first()


@pytest.fixture
def components_dict(db_session):
    """Получить словарь компонентов по категориям."""
    components = db_session.query(Component).all()
    result = {}
    for comp in components:
        cat_code = comp.category.code
        if cat_code not in result:
            result[cat_code] = []
        result[cat_code].append(comp)
    return result