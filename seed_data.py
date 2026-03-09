"""
Скрипт заполнения базы данных тестовыми данными.
Запуск: python seed_data.py
"""

import sys
from pathlib import Path

# Добавляем корень проекта в path
sys.path.insert(0, str(Path(__file__).parent))

from werkzeug.security import generate_password_hash
from common.database import init_db, get_session
from common.models import User, Category, Component, Build, BuildItem
from common.services.build_service import BuildService


def clear_data(session):
    """Очистка всех данных."""
    print("🗑️  Очистка базы данных...")
    session.query(BuildItem).delete()
    session.query(Build).delete()
    session.query(Component).delete()
    session.query(Category).delete()
    session.query(User).delete()
    session.commit()


def create_users(session):
    """Создание пользователей."""
    print("👥 Создание пользователей...")

    users = [
        User(
            username="admin",
            email="admin@pcbuilder.local",
            password_hash=generate_password_hash("admin"),
            role="admin",
            first_name="Администратор",
            is_active_user=True
        ),
        User(
            username="manager",
            email="manager@pcbuilder.local",
            password_hash=generate_password_hash("manager"),
            role="admin",
            first_name="Менеджер",
            last_name="Продаж",
            is_active_user=True
        ),
        User(
            username="user1",
            email="user1@example.com",
            password_hash=generate_password_hash("user123"),
            role="user",
            first_name="Иван",
            last_name="Петров",
            phone="+7 (999) 123-45-67",
            address="г. Москва, ул. Примерная, д. 1",
            is_active_user=True
        ),
        User(
            username="user2",
            email="user2@example.com",
            password_hash=generate_password_hash("user123"),
            role="user",
            first_name="Мария",
            last_name="Сидорова",
            phone="+7 (999) 987-65-43",
            is_active_user=True
        ),
    ]

    session.add_all(users)
    session.commit()
    print(f"   ✓ Создано {len(users)} пользователей")
    return users


def create_categories(session):
    """Создание категорий."""
    print("📁 Создание категорий...")

    categories = [
        Category(
            code="CPU",
            name="Процессоры",
            description="Центральные процессоры Intel и AMD",
            sort_order=1,
            is_required=True,
            allow_multiple=False,
            max_quantity=1
        ),
        Category(
            code="Motherboard",
            name="Материнские платы",
            description="Материнские платы различных форм-факторов",
            sort_order=2,
            is_required=True,
            allow_multiple=False,
            max_quantity=1
        ),
        Category(
            code="RAM",
            name="Оперативная память",
            description="Модули оперативной памяти DDR4 и DDR5",
            sort_order=3,
            is_required=True,
            allow_multiple=True,
            max_quantity=4
        ),
        Category(
            code="GPU",
            name="Видеокарты",
            description="Дискретные видеокарты NVIDIA и AMD",
            sort_order=4,
            is_required=False,
            allow_multiple=False,
            max_quantity=1
        ),
        Category(
            code="SSD",
            name="SSD накопители",
            description="Твердотельные накопители NVMe и SATA",
            sort_order=5,
            is_required=True,
            allow_multiple=True,
            max_quantity=4
        ),
        Category(
            code="HDD",
            name="HDD накопители",
            description="Жёсткие диски для хранения данных",
            sort_order=6,
            is_required=False,
            allow_multiple=True,
            max_quantity=4
        ),
        Category(
            code="PSU",
            name="Блоки питания",
            description="Блоки питания различной мощности",
            sort_order=7,
            is_required=True,
            allow_multiple=False,
            max_quantity=1
        ),
        Category(
            code="Case",
            name="Корпуса",
            description="Корпуса различных форм-факторов",
            sort_order=8,
            is_required=True,
            allow_multiple=False,
            max_quantity=1
        ),
        Category(
            code="Cooler",
            name="Охлаждение CPU",
            description="Системы охлаждения процессора",
            sort_order=9,
            is_required=False,
            allow_multiple=False,
            max_quantity=1
        ),
        Category(
            code="Fan",
            name="Вентиляторы",
            description="Корпусные вентиляторы",
            sort_order=10,
            is_required=False,
            allow_multiple=True,
            max_quantity=10
        ),
    ]

    session.add_all(categories)
    session.commit()
    print(f"   ✓ Создано {len(categories)} категорий")

    return {cat.code: cat for cat in categories}


def create_components(session, categories):
    """Создание компонентов."""
    print("🔧 Создание компонентов...")

    components = []

    # ==================== CPU ====================
    cpu_cat = categories["CPU"]
    cpus = [
        Component(
            category_id=cpu_cat.id,
            name="Intel Core i3-12100F",
            brand="Intel",
            model="i3-12100F",
            price=8500,
            stock=15,
            description="Бюджетный 4-ядерный процессор для офисных задач",
            specs={"socket": "LGA1700", "cores": 4, "threads": 8, "tdp": 58},
            is_active=True
        ),
        Component(
            category_id=cpu_cat.id,
            name="Intel Core i5-12400F",
            brand="Intel",
            model="i5-12400F",
            price=14500,
            stock=20,
            description="Отличный выбор для игр и работы",
            specs={"socket": "LGA1700", "cores": 6, "threads": 12, "tdp": 65},
            is_active=True
        ),
        Component(
            category_id=cpu_cat.id,
            name="Intel Core i5-13600KF",
            brand="Intel",
            model="i5-13600KF",
            price=28000,
            stock=12,
            description="Мощный процессор для игр и стриминга",
            specs={"socket": "LGA1700", "cores": 14, "threads": 20, "tdp": 125},
            is_active=True
        ),
        Component(
            category_id=cpu_cat.id,
            name="Intel Core i7-13700KF",
            brand="Intel",
            model="i7-13700KF",
            price=42000,
            stock=8,
            description="Топовый игровой процессор",
            specs={"socket": "LGA1700", "cores": 16, "threads": 24, "tdp": 125},
            is_active=True
        ),
        Component(
            category_id=cpu_cat.id,
            name="Intel Core i9-13900K",
            brand="Intel",
            model="i9-13900K",
            price=58000,
            stock=5,
            description="Флагман для рабочих станций",
            specs={"socket": "LGA1700", "cores": 24, "threads": 32, "tdp": 253},
            is_active=True
        ),
        Component(
            category_id=cpu_cat.id,
            name="AMD Ryzen 5 7600",
            brand="AMD",
            model="Ryzen 5 7600",
            price=19000,
            stock=14,
            description="Эффективный 6-ядерный процессор Zen 4",
            specs={"socket": "AM5", "cores": 6, "threads": 12, "tdp": 65},
            is_active=True
        ),
        Component(
            category_id=cpu_cat.id,
            name="AMD Ryzen 7 7700X",
            brand="AMD",
            model="Ryzen 7 7700X",
            price=32000,
            stock=10,
            description="Мощный 8-ядерный процессор",
            specs={"socket": "AM5", "cores": 8, "threads": 16, "tdp": 105},
            is_active=True
        ),
        Component(
            category_id=cpu_cat.id,
            name="AMD Ryzen 9 7950X",
            brand="AMD",
            model="Ryzen 9 7950X",
            price=55000,
            stock=6,
            description="Флагман AMD для рабочих станций",
            specs={"socket": "AM5", "cores": 16, "threads": 32, "tdp": 170},
            is_active=True
        ),
        Component(
            category_id=cpu_cat.id,
            name="AMD Ryzen 5 5600",
            brand="AMD",
            model="Ryzen 5 5600",
            price=12000,
            stock=25,
            description="Популярный 6-ядерный процессор",
            specs={"socket": "AM4", "cores": 6, "threads": 12, "tdp": 65},
            is_active=True
        ),
        Component(
            category_id=cpu_cat.id,
            name="AMD Ryzen 7 5700X",
            brand="AMD",
            model="Ryzen 7 5700X",
            price=18000,
            stock=12,
            description="8-ядерный процессор для требовательных задач",
            specs={"socket": "AM4", "cores": 8, "threads": 16, "tdp": 65},
            is_active=True
        ),
    ]
    components.extend(cpus)

    # ==================== Motherboard ====================
    mb_cat = categories["Motherboard"]
    motherboards = [
        Component(
            category_id=mb_cat.id,
            name="ASUS PRIME B660M-A D4",
            brand="ASUS",
            model="PRIME B660M-A D4",
            price=11000,
            stock=15,
            description="Надёжная материнская плата mATX с DDR4",
            specs={"socket": "LGA1700", "form_factor": "mATX", "ram_type": "DDR4", "ram_slots": 4, "m2_slots": 2},
            is_active=True
        ),
        Component(
            category_id=mb_cat.id,
            name="MSI PRO B660M-A DDR4",
            brand="MSI",
            model="PRO B660M-A DDR4",
            price=10500,
            stock=18,
            description="Компактная плата для Intel 12/13",
            specs={"socket": "LGA1700", "form_factor": "mATX", "ram_type": "DDR4", "ram_slots": 2, "m2_slots": 2},
            is_active=True
        ),
        Component(
            category_id=mb_cat.id,
            name="Gigabyte B760 GAMING X DDR4",
            brand="Gigabyte",
            model="B760 GAMING X DDR4",
            price=14000,
            stock=10,
            description="Игровая материнская плата ATX",
            specs={"socket": "LGA1700", "form_factor": "ATX", "ram_type": "DDR4", "ram_slots": 4, "m2_slots": 3},
            is_active=True
        ),
        Component(
            category_id=mb_cat.id,
            name="ASUS ROG STRIX B760-F GAMING",
            brand="ASUS",
            model="ROG STRIX B760-F",
            price=22000,
            stock=8,
            description="Премиальная игровая плата с DDR5",
            specs={"socket": "LGA1700", "form_factor": "ATX", "ram_type": "DDR5", "ram_slots": 4, "m2_slots": 4},
            is_active=True
        ),
        Component(
            category_id=mb_cat.id,
            name="MSI MAG Z790 TOMAHAWK",
            brand="MSI",
            model="MAG Z790 TOMAHAWK",
            price=32000,
            stock=6,
            description="Топовая плата для разгона",
            specs={"socket": "LGA1700", "form_factor": "ATX", "ram_type": "DDR5", "ram_slots": 4, "m2_slots": 5},
            is_active=True
        ),
        Component(
            category_id=mb_cat.id,
            name="ASUS PRIME B650M-A",
            brand="ASUS",
            model="PRIME B650M-A",
            price=15000,
            stock=12,
            description="Доступная плата AM5 с DDR5",
            specs={"socket": "AM5", "form_factor": "mATX", "ram_type": "DDR5", "ram_slots": 4, "m2_slots": 2},
            is_active=True
        ),
        Component(
            category_id=mb_cat.id,
            name="MSI MAG B650 TOMAHAWK",
            brand="MSI",
            model="MAG B650 TOMAHAWK",
            price=24000,
            stock=8,
            description="Игровая плата AM5",
            specs={"socket": "AM5", "form_factor": "ATX", "ram_type": "DDR5", "ram_slots": 4, "m2_slots": 3},
            is_active=True
        ),
        Component(
            category_id=mb_cat.id,
            name="ASUS PRIME B550M-A",
            brand="ASUS",
            model="PRIME B550M-A",
            price=9500,
            stock=20,
            description="Бюджетная плата для Ryzen 5000",
            specs={"socket": "AM4", "form_factor": "mATX", "ram_type": "DDR4", "ram_slots": 4, "m2_slots": 2},
            is_active=True
        ),
        Component(
            category_id=mb_cat.id,
            name="MSI B550 TOMAHAWK",
            brand="MSI",
            model="B550 TOMAHAWK",
            price=15000,
            stock=10,
            description="Надёжная игровая плата AM4",
            specs={"socket": "AM4", "form_factor": "ATX", "ram_type": "DDR4", "ram_slots": 4, "m2_slots": 2},
            is_active=True
        ),
    ]
    components.extend(motherboards)

    # ==================== RAM ====================
    ram_cat = categories["RAM"]
    rams = [
        Component(
            category_id=ram_cat.id,
            name="Kingston Fury Beast 16GB (2x8GB) DDR4-3200",
            brand="Kingston",
            model="Fury Beast DDR4-3200",
            price=3800,
            stock=30,
            description="Комплект 2x8 ГБ для игровых сборок",
            specs={"type": "DDR4", "capacity_gb": 16, "modules": 2, "speed_mhz": 3200},
            is_active=True
        ),
        Component(
            category_id=ram_cat.id,
            name="Corsair Vengeance LPX 16GB (2x8GB) DDR4-3600",
            brand="Corsair",
            model="Vengeance LPX DDR4-3600",
            price=4500,
            stock=25,
            description="Быстрая память с низким профилем",
            specs={"type": "DDR4", "capacity_gb": 16, "modules": 2, "speed_mhz": 3600},
            is_active=True
        ),
        Component(
            category_id=ram_cat.id,
            name="G.Skill Trident Z RGB 32GB (2x16GB) DDR4-3600",
            brand="G.Skill",
            model="Trident Z RGB DDR4-3600",
            price=9000,
            stock=15,
            description="32 ГБ с RGB подсветкой",
            specs={"type": "DDR4", "capacity_gb": 32, "modules": 2, "speed_mhz": 3600},
            is_active=True
        ),
        Component(
            category_id=ram_cat.id,
            name="Kingston Fury Beast 32GB (2x16GB) DDR5-5600",
            brand="Kingston",
            model="Fury Beast DDR5-5600",
            price=9500,
            stock=18,
            description="Доступная память DDR5",
            specs={"type": "DDR5", "capacity_gb": 32, "modules": 2, "speed_mhz": 5600},
            is_active=True
        ),
        Component(
            category_id=ram_cat.id,
            name="Corsair Dominator Platinum RGB 32GB DDR5-6000",
            brand="Corsair",
            model="Dominator Platinum DDR5-6000",
            price=14000,
            stock=10,
            description="Премиальная память DDR5 с RGB",
            specs={"type": "DDR5", "capacity_gb": 32, "modules": 2, "speed_mhz": 6000},
            is_active=True
        ),
        Component(
            category_id=ram_cat.id,
            name="G.Skill Trident Z5 RGB 64GB (2x32GB) DDR5-6400",
            brand="G.Skill",
            model="Trident Z5 RGB DDR5-6400",
            price=28000,
            stock=5,
            description="Топовая память DDR5",
            specs={"type": "DDR5", "capacity_gb": 64, "modules": 2, "speed_mhz": 6400},
            is_active=True
        ),
    ]
    components.extend(rams)

    # ==================== GPU ====================
    gpu_cat = categories["GPU"]
    gpus = [
        Component(
            category_id=gpu_cat.id,
            name="NVIDIA GeForce RTX 3060 12GB",
            brand="NVIDIA",
            model="RTX 3060",
            price=30000,
            stock=15,
            description="Отличная карта для 1080p с RTX",
            specs={"memory_gb": 12, "tdp": 170, "length_mm": 242},
            is_active=True
        ),
        Component(
            category_id=gpu_cat.id,
            name="NVIDIA GeForce RTX 4060 8GB",
            brand="NVIDIA",
            model="RTX 4060",
            price=35000,
            stock=12,
            description="Новое поколение для 1080p/1440p",
            specs={"memory_gb": 8, "tdp": 115, "length_mm": 240},
            is_active=True
        ),
        Component(
            category_id=gpu_cat.id,
            name="NVIDIA GeForce RTX 4070 12GB",
            brand="NVIDIA",
            model="RTX 4070",
            price=55000,
            stock=10,
            description="Мощная карта для 1440p",
            specs={"memory_gb": 12, "tdp": 200, "length_mm": 285},
            is_active=True
        ),
        Component(
            category_id=gpu_cat.id,
            name="NVIDIA GeForce RTX 4070 Ti SUPER 16GB",
            brand="NVIDIA",
            model="RTX 4070 Ti SUPER",
            price=80000,
            stock=8,
            description="Для требовательных игр в 4K",
            specs={"memory_gb": 16, "tdp": 285, "length_mm": 310},
            is_active=True
        ),
        Component(
            category_id=gpu_cat.id,
            name="NVIDIA GeForce RTX 4080 SUPER 16GB",
            brand="NVIDIA",
            model="RTX 4080 SUPER",
            price=105000,
            stock=5,
            description="Премиальная производительность в 4K",
            specs={"memory_gb": 16, "tdp": 320, "length_mm": 336},
            is_active=True
        ),
        Component(
            category_id=gpu_cat.id,
            name="NVIDIA GeForce RTX 4090 24GB",
            brand="NVIDIA",
            model="RTX 4090",
            price=180000,
            stock=3,
            description="Флагман для 4K и профессионалов",
            specs={"memory_gb": 24, "tdp": 450, "length_mm": 358},
            is_active=True
        ),
        Component(
            category_id=gpu_cat.id,
            name="AMD Radeon RX 6600 8GB",
            brand="AMD",
            model="RX 6600",
            price=22000,
            stock=18,
            description="Бюджетная карта для 1080p",
            specs={"memory_gb": 8, "tdp": 132, "length_mm": 230},
            is_active=True
        ),
        Component(
            category_id=gpu_cat.id,
            name="AMD Radeon RX 7600 8GB",
            brand="AMD",
            model="RX 7600",
            price=32000,
            stock=10,
            description="Доступная карта нового поколения",
            specs={"memory_gb": 8, "tdp": 165, "length_mm": 260},
            is_active=True
        ),
        Component(
            category_id=gpu_cat.id,
            name="AMD Radeon RX 7800 XT 16GB",
            brand="AMD",
            model="RX 7800 XT",
            price=55000,
            stock=7,
            description="Отличный выбор для 1440p",
            specs={"memory_gb": 16, "tdp": 263, "length_mm": 290},
            is_active=True
        ),
    ]
    components.extend(gpus)

    # ==================== SSD ====================
    ssd_cat = categories["SSD"]
    ssds = [
        Component(
            category_id=ssd_cat.id,
            name="Kingston NV2 500GB NVMe",
            brand="Kingston",
            model="NV2 500GB",
            price=3500,
            stock=30,
            description="Бюджетный NVMe SSD",
            specs={"capacity_gb": 500, "interface": "NVMe", "form_factor": "M.2"},
            is_active=True
        ),
        Component(
            category_id=ssd_cat.id,
            name="Samsung 980 500GB NVMe",
            brand="Samsung",
            model="980 500GB",
            price=4500,
            stock=25,
            description="Надёжный NVMe от Samsung",
            specs={"capacity_gb": 500, "interface": "NVMe", "form_factor": "M.2"},
            is_active=True
        ),
        Component(
            category_id=ssd_cat.id,
            name="Samsung 980 PRO 1TB NVMe",
            brand="Samsung",
            model="980 PRO 1TB",
            price=9000,
            stock=20,
            description="Высокопроизводительный NVMe PCIe 4.0",
            specs={"capacity_gb": 1000, "interface": "NVMe", "form_factor": "M.2"},
            is_active=True
        ),
        Component(
            category_id=ssd_cat.id,
            name="WD Black SN850X 1TB NVMe",
            brand="Western Digital",
            model="SN850X 1TB",
            price=10000,
            stock=15,
            description="Топовый игровой SSD",
            specs={"capacity_gb": 1000, "interface": "NVMe", "form_factor": "M.2"},
            is_active=True
        ),
        Component(
            category_id=ssd_cat.id,
            name="Samsung 990 PRO 2TB NVMe",
            brand="Samsung",
            model="990 PRO 2TB",
            price=18000,
            stock=10,
            description="Флагманский накопитель",
            specs={"capacity_gb": 2000, "interface": "NVMe", "form_factor": "M.2"},
            is_active=True
        ),
    ]
    components.extend(ssds)

    # ==================== HDD ====================
    hdd_cat = categories["HDD"]
    hdds = [
        Component(
            category_id=hdd_cat.id,
            name="Seagate Barracuda 1TB",
            brand="Seagate",
            model="Barracuda 1TB",
            price=3500,
            stock=25,
            description="Базовый HDD для хранения",
            specs={"capacity_gb": 1000, "interface": "SATA", "form_factor": "3.5", "rpm": 7200},
            is_active=True
        ),
        Component(
            category_id=hdd_cat.id,
            name="WD Blue 2TB",
            brand="Western Digital",
            model="Blue 2TB",
            price=5000,
            stock=20,
            description="Надёжный HDD",
            specs={"capacity_gb": 2000, "interface": "SATA", "form_factor": "3.5", "rpm": 7200},
            is_active=True
        ),
        Component(
            category_id=hdd_cat.id,
            name="Seagate Barracuda 4TB",
            brand="Seagate",
            model="Barracuda 4TB",
            price=8000,
            stock=15,
            description="Вместительный накопитель",
            specs={"capacity_gb": 4000, "interface": "SATA", "form_factor": "3.5", "rpm": 5400},
            is_active=True
        ),
    ]
    components.extend(hdds)

    # ==================== PSU ====================
    psu_cat = categories["PSU"]
    psus = [
        Component(
            category_id=psu_cat.id,
            name="be quiet! System Power 10 450W",
            brand="be quiet!",
            model="System Power 10 450W",
            price=4000,
            stock=20,
            description="Тихий БП для офисных сборок",
            specs={"wattage": 450, "efficiency": "80+ Bronze", "modular": False},
            is_active=True
        ),
        Component(
            category_id=psu_cat.id,
            name="Corsair CV550 550W",
            brand="Corsair",
            model="CV550",
            price=4500,
            stock=18,
            description="Базовый БП для бюджетных сборок",
            specs={"wattage": 550, "efficiency": "80+ Bronze", "modular": False},
            is_active=True
        ),
        Component(
            category_id=psu_cat.id,
            name="Corsair RM650 650W",
            brand="Corsair",
            model="RM650",
            price=7500,
            stock=15,
            description="Модульный БП для игровых сборок",
            specs={"wattage": 650, "efficiency": "80+ Gold", "modular": True},
            is_active=True
        ),
        Component(
            category_id=psu_cat.id,
            name="Seasonic Focus GX-750 750W",
            brand="Seasonic",
            model="Focus GX-750",
            price=10000,
            stock=12,
            description="Премиальный модульный БП",
            specs={"wattage": 750, "efficiency": "80+ Gold", "modular": True},
            is_active=True
        ),
        Component(
            category_id=psu_cat.id,
            name="be quiet! Straight Power 12 850W",
            brand="be quiet!",
            model="Straight Power 12 850W",
            price=14000,
            stock=10,
            description="Тихий и мощный БП",
            specs={"wattage": 850, "efficiency": "80+ Platinum", "modular": True},
            is_active=True
        ),
        Component(
            category_id=psu_cat.id,
            name="Corsair RM1000x 1000W",
            brand="Corsair",
            model="RM1000x",
            price=18000,
            stock=8,
            description="Для мощных рабочих станций",
            specs={"wattage": 1000, "efficiency": "80+ Gold", "modular": True},
            is_active=True
        ),
    ]
    components.extend(psus)

    # ==================== Case ====================
    case_cat = categories["Case"]
    cases = [
        Component(
            category_id=case_cat.id,
            name="Deepcool MATREXX 40",
            brand="Deepcool",
            model="MATREXX 40",
            price=3500,
            stock=15,
            description="Компактный mATX корпус",
            specs={"form_factor": ["mATX", "ITX"], "max_gpu_length": 320, "max_cooler_height": 165},
            is_active=True
        ),
        Component(
            category_id=case_cat.id,
            name="NZXT H510",
            brand="NZXT",
            model="H510",
            price=7000,
            stock=12,
            description="Стильный корпус с отличной вентиляцией",
            specs={"form_factor": ["ATX", "mATX", "ITX"], "max_gpu_length": 381, "max_cooler_height": 165},
            is_active=True
        ),
        Component(
            category_id=case_cat.id,
            name="Fractal Design Meshify C",
            brand="Fractal Design",
            model="Meshify C",
            price=9000,
            stock=10,
            description="Компактный с отличным воздушным потоком",
            specs={"form_factor": ["ATX", "mATX", "ITX"], "max_gpu_length": 315, "max_cooler_height": 172},
            is_active=True
        ),
        Component(
            category_id=case_cat.id,
            name="Lian Li LANCOOL II Mesh",
            brand="Lian Li",
            model="LANCOOL II Mesh",
            price=10000,
            stock=8,
            description="Просторный с mesh-панелью",
            specs={"form_factor": ["ATX", "mATX", "ITX"], "max_gpu_length": 384, "max_cooler_height": 176},
            is_active=True
        ),
        Component(
            category_id=case_cat.id,
            name="Corsair 4000D Airflow",
            brand="Corsair",
            model="4000D Airflow",
            price=11000,
            stock=10,
            description="Премиальный корпус с вентиляцией",
            specs={"form_factor": ["ATX", "mATX", "ITX"], "max_gpu_length": 360, "max_cooler_height": 170},
            is_active=True
        ),
        Component(
            category_id=case_cat.id,
            name="be quiet! Pure Base 500DX",
            brand="be quiet!",
            model="Pure Base 500DX",
            price=12000,
            stock=7,
            description="Тихий корпус с RGB",
            specs={"form_factor": ["ATX", "mATX", "ITX"], "max_gpu_length": 369, "max_cooler_height": 190},
            is_active=True
        ),
    ]
    components.extend(cases)

    # ==================== Cooler ====================
    cooler_cat = categories["Cooler"]
    coolers = [
        Component(
            category_id=cooler_cat.id,
            name="Deepcool AK400",
            brand="Deepcool",
            model="AK400",
            price=2500,
            stock=25,
            description="Доступный башенный кулер",
            specs={"type": "tower", "height_mm": 155, "tdp_rating": 220, "socket": ["LGA1700", "AM4", "AM5"]},
            is_active=True
        ),
        Component(
            category_id=cooler_cat.id,
            name="be quiet! Pure Rock 2",
            brand="be quiet!",
            model="Pure Rock 2",
            price=3500,
            stock=20,
            description="Тихий башенный кулер",
            specs={"type": "tower", "height_mm": 155, "tdp_rating": 150, "socket": ["LGA1700", "AM4", "AM5"]},
            is_active=True
        ),
        Component(
            category_id=cooler_cat.id,
            name="Noctua NH-U12S redux",
            brand="Noctua",
            model="NH-U12S redux",
            price=5500,
            stock=15,
            description="Премиальный кулер от Noctua",
            specs={"type": "tower", "height_mm": 158, "tdp_rating": 200, "socket": ["LGA1700", "AM4", "AM5"]},
            is_active=True
        ),
        Component(
            category_id=cooler_cat.id,
            name="be quiet! Dark Rock Pro 4",
            brand="be quiet!",
            model="Dark Rock Pro 4",
            price=8000,
            stock=10,
            description="Топовый башенный кулер",
            specs={"type": "tower", "height_mm": 163, "tdp_rating": 250, "socket": ["LGA1700", "AM4", "AM5"]},
            is_active=True
        ),
        Component(
            category_id=cooler_cat.id,
            name="NZXT Kraken X53 RGB 240mm",
            brand="NZXT",
            model="Kraken X53 RGB",
            price=12000,
            stock=8,
            description="СВО 240мм с RGB",
            specs={"type": "aio", "radiator_mm": 240, "tdp_rating": 300, "socket": ["LGA1700", "AM4", "AM5"]},
            is_active=True
        ),
        Component(
            category_id=cooler_cat.id,
            name="Corsair iCUE H150i Elite 360mm",
            brand="Corsair",
            model="H150i Elite",
            price=18000,
            stock=6,
            description="Премиальная СВО 360мм",
            specs={"type": "aio", "radiator_mm": 360, "tdp_rating": 350, "socket": ["LGA1700", "AM4", "AM5"]},
            is_active=True
        ),
    ]
    components.extend(coolers)

    # ==================== Fan ====================
    fan_cat = categories["Fan"]
    fans = [
        Component(
            category_id=fan_cat.id,
            name="be quiet! Pure Wings 2 120mm",
            brand="be quiet!",
            model="Pure Wings 2 120mm",
            price=800,
            stock=50,
            description="Тихий вентилятор 120мм",
            specs={"size_mm": 120, "rpm_max": 1500, "noise_db": 19},
            is_active=True
        ),
        Component(
            category_id=fan_cat.id,
            name="Arctic P12 PWM PST",
            brand="Arctic",
            model="P12 PWM PST",
            price=600,
            stock=60,
            description="Доступный вентилятор",
            specs={"size_mm": 120, "rpm_max": 1800, "noise_db": 23},
            is_active=True
        ),
        Component(
            category_id=fan_cat.id,
            name="Noctua NF-A12x25 PWM",
            brand="Noctua",
            model="NF-A12x25",
            price=2500,
            stock=25,
            description="Премиальный вентилятор",
            specs={"size_mm": 120, "rpm_max": 2000, "noise_db": 22},
            is_active=True
        ),
        Component(
            category_id=fan_cat.id,
            name="Corsair LL120 RGB",
            brand="Corsair",
            model="LL120 RGB",
            price=2000,
            stock=30,
            description="Вентилятор с RGB",
            specs={"size_mm": 120, "rpm_max": 1500, "noise_db": 25, "rgb": True},
            is_active=True
        ),
    ]
    components.extend(fans)

    session.add_all(components)
    session.commit()
    print(f"   ✓ Создано {len(components)} компонентов")


def create_templates(session, categories):
    """Создание шаблонов сборок."""
    print("📋 Создание шаблонов сборок...")

    build_service = BuildService(session)

    def get_component(category_code, name_contains):
        return session.query(Component).join(Category).filter(
            Category.code == category_code,
            Component.name.ilike(f"%{name_contains}%"),
            Component.stock > 0
        ).first()

    # 1. Офисная сборка
    office_build = Build(
        name="Офисный ПК",
        description="Компактная сборка для офисных задач",
        build_type="office",
        is_template=True,
        is_public=True
    )
    session.add(office_build)
    session.flush()

    office_components = [
        (get_component("CPU", "i3-12100"), 1),
        (get_component("Motherboard", "PRIME B660M-A D4"), 1),
        (get_component("RAM", "Kingston Fury Beast 16GB"), 1),
        (get_component("SSD", "Kingston NV2 500GB"), 1),
        (get_component("PSU", "System Power 10 450W"), 1),
        (get_component("Case", "MATREXX 40"), 1),
    ]

    for comp, qty in office_components:
        if comp:
            session.add(BuildItem(build_id=office_build.id, component_id=comp.id, quantity=qty))

    # 2. Игровая сборка
    gaming_build = Build(
        name="Игровой ПК",
        description="Сбалансированная сборка для игр в 1080p/1440p",
        build_type="gaming",
        is_template=True,
        is_public=True
    )
    session.add(gaming_build)
    session.flush()

    gaming_components = [
        (get_component("CPU", "i5-12400F"), 1),
        (get_component("Motherboard", "B760 GAMING X"), 1),
        (get_component("RAM", "Corsair Vengeance LPX 16GB"), 1),
        (get_component("GPU", "RTX 4060"), 1),
        (get_component("SSD", "Samsung 980 PRO 1TB"), 1),
        (get_component("PSU", "RM650"), 1),
        (get_component("Case", "NZXT H510"), 1),
        (get_component("Cooler", "AK400"), 1),
    ]

    for comp, qty in gaming_components:
        if comp:
            session.add(BuildItem(build_id=gaming_build.id, component_id=comp.id, quantity=qty))

    # 3. Игровая премиум
    gaming_premium = Build(
        name="Премиум Игровой ПК",
        description="Мощная сборка для игр в 4K",
        build_type="gaming",
        is_template=True,
        is_public=True
    )
    session.add(gaming_premium)
    session.flush()

    premium_components = [
        (get_component("CPU", "i7-13700KF"), 1),
        (get_component("Motherboard", "ROG STRIX B760"), 1),
        (get_component("RAM", "Corsair Dominator Platinum RGB 32GB"), 1),
        (get_component("GPU", "RTX 4080 SUPER"), 1),
        (get_component("SSD", "WD Black SN850X"), 1),
        (get_component("PSU", "Straight Power 12 850W"), 1),
        (get_component("Case", "4000D Airflow"), 1),
        (get_component("Cooler", "Dark Rock Pro 4"), 1),
    ]

    for comp, qty in premium_components:
        if comp:
            session.add(BuildItem(build_id=gaming_premium.id, component_id=comp.id, quantity=qty))

    # 4. Рабочая станция
    workstation_build = Build(
        name="Рабочая станция для 3D",
        description="Мощная система для рендера и 3D",
        build_type="workstation",
        is_template=True,
        is_public=True
    )
    session.add(workstation_build)
    session.flush()

    workstation_components = [
        (get_component("CPU", "Ryzen 9 7950X"), 1),
        (get_component("Motherboard", "MAG B650 TOMAHAWK"), 1),
        (get_component("RAM", "G.Skill Trident Z5 RGB 64GB"), 1),
        (get_component("GPU", "RTX 4090"), 1),
        (get_component("SSD", "Samsung 990 PRO 2TB"), 1),
        (get_component("HDD", "Seagate Barracuda 4TB"), 1),
        (get_component("PSU", "RM1000x"), 1),
        (get_component("Case", "Pure Base 500DX"), 1),
        (get_component("Cooler", "H150i Elite"), 1),
    ]

    for comp, qty in workstation_components:
        if comp:
            session.add(BuildItem(build_id=workstation_build.id, component_id=comp.id, quantity=qty))

    session.commit()

    # Обновляем статистику
    for build in [office_build, gaming_build, gaming_premium, workstation_build]:
        build_service._update_build_stats(build)

    print("   ✓ Создано 4 шаблона сборок")


def main():
    """Главная функция."""
    print("\n" + "=" * 50)
    print("🚀 Заполнение базы данных тестовыми данными")
    print("=" * 50 + "\n")

    init_db()
    session = get_session()

    try:
        clear_data(session)
        create_users(session)
        categories = create_categories(session)
        create_components(session, categories)
        create_templates(session, categories)

        print("\n" + "=" * 50)
        print("✅ База данных успешно заполнена!")
        print("=" * 50)
        print("\n📌 Учётные данные:")
        print("   Администратор: admin / admin")
        print("   Менеджер: manager / manager")
        print("   Пользователь: user1 / user123")
        print("\n")

    except Exception as e:
        session.rollback()
        print(f"\n❌ Ошибка: {e}")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
