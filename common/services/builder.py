"""
Реализация паттерна Builder (Строитель) для сборки ПК.

Паттерн позволяет пошагово конструировать сложный объект (сборку ПК),
проверяя совместимость на каждом этапе.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Tuple
from sqlalchemy.orm import Session
from datetime import datetime

from common.models import (
    Component, Category, Build, BuildItem,
    User, Order, OrderItem, OrderHistory
)
from common.services.compatibility import CompatibilityChecker, CompatibilityIssue


class BuildResult:
    """Результат сборки ПК."""

    def __init__(self):
        self.items: Dict[str, List[Tuple[Component, int]]] = {}  # category -> [(component, qty)]
        self.total_price: float = 0.0
        self.total_tdp: int = 0
        self.issues: List[CompatibilityIssue] = []

    def add_component(self, component: Component, quantity: int = 1) -> None:
        """Добавить компонент."""
        cat_code = component.category.code
        if cat_code not in self.items:
            self.items[cat_code] = []

        # Проверяем, есть ли уже такой компонент
        for i, (comp, qty) in enumerate(self.items[cat_code]):
            if comp.id == component.id:
                self.items[cat_code][i] = (comp, qty + quantity)
                self.total_price += component.price * quantity
                self.total_tdp += component.get_spec("tdp", 0) * quantity
                return

        self.items[cat_code].append((component, quantity))
        self.total_price += component.price * quantity
        self.total_tdp += component.get_spec("tdp", 0) * quantity

    def get_components_flat(self) -> List[Tuple[Component, int]]:
        """Получить плоский список всех компонентов."""
        result = []
        for items in self.items.values():
            result.extend(items)
        return result

    def is_valid(self) -> bool:
        """Проверить, нет ли критических ошибок."""
        return not any(issue.level == "error" for issue in self.issues)

    def __repr__(self):
        return f"<BuildResult(items={len(self.items)}, total={self.total_price:.2f}, valid={self.is_valid()})>"


class PCBuilder(ABC):
    """Абстрактный строитель ПК."""

    @abstractmethod
    def reset(self) -> 'PCBuilder':
        """Сбросить текущую сборку."""
        pass

    @abstractmethod
    def add_component(self, component_id: int, quantity: int = 1) -> 'PCBuilder':
        """Добавить компонент."""
        pass

    @abstractmethod
    def remove_component(self, component_id: int) -> 'PCBuilder':
        """Удалить компонент."""
        pass

    @abstractmethod
    def get_result(self) -> BuildResult:
        """Получить результат сборки."""
        pass

    @abstractmethod
    def validate(self) -> List[CompatibilityIssue]:
        """Проверить совместимость."""
        pass


class ConcretePCBuilder(PCBuilder):
    """
    Конкретный строитель ПК.

    Реализует пошаговую сборку с проверкой:
    - Наличия компонентов на складе
    - Совместимости компонентов
    """

    def __init__(self, session: Session):
        self.session = session
        self.result = BuildResult()
        self.compatibility_checker = CompatibilityChecker(session)

    def reset(self) -> 'ConcretePCBuilder':
        """Сбросить текущую сборку."""
        self.result = BuildResult()
        return self

    def add_component(self, component_id: int, quantity: int = 1) -> 'ConcretePCBuilder':
        """
        Добавить компонент в сборку.

        Args:
            component_id: ID компонента
            quantity: Количество

        Returns:
            Self для цепочки вызовов

        Raises:
            ValueError: Если компонент не найден или нет в наличии
        """
        component = self.session.query(Component).filter_by(
            id=component_id,
            is_active=True
        ).first()

        if not component:
            raise ValueError(f"Компонент с ID {component_id} не найден")

        if component.stock < quantity:
            raise ValueError(
                f"Недостаточно товара '{component.name}' на складе "
                f"(требуется: {quantity}, доступно: {component.stock})"
            )

        # Проверяем ограничения категории
        category = component.category
        if not category.allow_multiple:
            # Заменяем существующий компонент этой категории
            if category.code in self.result.items:
                old_items = self.result.items[category.code]
                for comp, qty in old_items:
                    self.result.total_price -= comp.price * qty
                    self.result.total_tdp -= comp.get_spec("tdp", 0) * qty
                del self.result.items[category.code]

        self.result.add_component(component, quantity)
        return self

    def remove_component(self, component_id: int) -> 'ConcretePCBuilder':
        """Удалить компонент из сборки."""
        for cat_code, items in self.result.items.items():
            for i, (comp, qty) in enumerate(items):
                if comp.id == component_id:
                    self.result.total_price -= comp.price * qty
                    self.result.total_tdp -= comp.get_spec("tdp", 0) * qty
                    items.pop(i)
                    if not items:
                        del self.result.items[cat_code]
                    return self
        return self

    def validate(self) -> List[CompatibilityIssue]:
        """Проверить совместимость текущей сборки."""
        # Создаём временный Build объект для проверки
        temp_build = Build(name="temp")
        temp_build.items = []

        for items in self.result.items.values():
            for comp, qty in items:
                temp_build.items.append(BuildItem(
                    component=comp,
                    component_id=comp.id,
                    quantity=qty
                ))

        issues = self.compatibility_checker.check_build(temp_build)
        self.result.issues = issues
        return issues

    def get_result(self) -> BuildResult:
        """Получить результат сборки с проверкой совместимости."""
        self.validate()
        return self.result


class Director:
    """
    Директор управляет процессом сборки.

    Предоставляет готовые конфигурации:
    - Офисный ПК
    - Игровой ПК
    - Рабочая станция для 3D
    """

    def __init__(self, builder: PCBuilder, session: Session):
        self.builder = builder
        self.session = session

    def _get_component_by_criteria(
            self,
            category_code: str,
            min_price: float = 0,
            max_price: float = float('inf'),
            specs_filter: Dict = None
    ) -> Optional[Component]:
        """Найти подходящий компонент по критериям."""
        query = self.session.query(Component).join(Category).filter(
            Category.code == category_code,
            Component.is_active == True,
            Component.stock > 0,
            Component.price >= min_price,
            Component.price <= max_price
        )

        # Сортируем по цене (берём средний вариант)
        components = query.order_by(Component.price).all()

        if not components:
            return None

        # Если есть фильтр по характеристикам
        if specs_filter:
            for comp in components:
                match = True
                for key, value in specs_filter.items():
                    if comp.get_spec(key) != value:
                        match = False
                        break
                if match:
                    return comp

        # Возвращаем средний по цене
        mid_index = len(components) // 2
        return components[mid_index]

    def build_office_pc(self) -> BuildResult:
        """
        Собрать офисный ПК.

        Характеристики:
        - Бюджетный CPU со встроенной графикой
        - 16 ГБ RAM
        - 256-512 ГБ SSD
        - Компактный корпус
        """
        self.builder.reset()

        # CPU со встроенной графикой (без внешней GPU)
        cpu = self._get_component_by_criteria("CPU", max_price=15000)
        if cpu:
            self.builder.add_component(cpu.id)

        # Материнская плата
        mb = self._get_component_by_criteria("Motherboard", max_price=10000)
        if mb:
            self.builder.add_component(mb.id)

        # RAM 16 ГБ
        ram = self._get_component_by_criteria("RAM", max_price=5000)
        if ram:
            self.builder.add_component(ram.id)

        # SSD 256-512 ГБ
        ssd = self._get_component_by_criteria("SSD", max_price=5000)
        if ssd:
            self.builder.add_component(ssd.id)

        # Корпус компактный
        case = self._get_component_by_criteria("Case", max_price=5000)
        if case:
            self.builder.add_component(case.id)

        # БП 400-500W
        psu = self._get_component_by_criteria("PSU", max_price=5000)
        if psu:
            self.builder.add_component(psu.id)

        # Кулер
        cooler = self._get_component_by_criteria("Cooler", max_price=2000)
        if cooler:
            self.builder.add_component(cooler.id)

        return self.builder.get_result()

    def build_gaming_pc(self) -> BuildResult:
        """
        Собрать игровой ПК.

        Характеристики:
        - Мощный CPU
        - Дискретная GPU
        - 32 ГБ RAM
        - NVMe SSD 1 ТБ
        - Качественный БП
        """
        self.builder.reset()

        # Мощный CPU
        cpu = self._get_component_by_criteria("CPU", min_price=20000, max_price=40000)
        if cpu:
            self.builder.add_component(cpu.id)

        # Игровая материнская плата
        mb = self._get_component_by_criteria("Motherboard", min_price=15000, max_price=25000)
        if mb:
            self.builder.add_component(mb.id)

        # Мощная видеокарта
        gpu = self._get_component_by_criteria("GPU", min_price=40000, max_price=80000)
        if gpu:
            self.builder.add_component(gpu.id)

        # RAM 32 ГБ (2x16)
        ram = self._get_component_by_criteria("RAM", min_price=8000, max_price=15000)
        if ram:
            self.builder.add_component(ram.id)

        # NVMe SSD 1 ТБ
        ssd = self._get_component_by_criteria("SSD", min_price=8000, max_price=15000)
        if ssd:
            self.builder.add_component(ssd.id)

        # Просторный корпус
        case = self._get_component_by_criteria("Case", min_price=8000, max_price=15000)
        if case:
            self.builder.add_component(case.id)

        # Мощный БП 750-850W
        psu = self._get_component_by_criteria("PSU", min_price=10000, max_price=15000)
        if psu:
            self.builder.add_component(psu.id)

        # Башенный кулер
        cooler = self._get_component_by_criteria("Cooler", min_price=4000, max_price=8000)
        if cooler:
            self.builder.add_component(cooler.id)

        return self.builder.get_result()

    def build_workstation(self) -> BuildResult:
        """
        Собрать рабочую станцию для 3D/рендера.

        Характеристики:
        - Топовый многоядерный CPU
        - Профессиональная или топовая GPU
        - 64+ ГБ RAM
        - Несколько быстрых SSD
        - Очень мощный БП
        """
        self.builder.reset()

        # Топовый CPU
        cpu = self._get_component_by_criteria("CPU", min_price=40000)
        if cpu:
            self.builder.add_component(cpu.id)

        # Топовая материнская плата
        mb = self._get_component_by_criteria("Motherboard", min_price=25000)
        if mb:
            self.builder.add_component(mb.id)

        # Топовая видеокарта
        gpu = self._get_component_by_criteria("GPU", min_price=80000)
        if gpu:
            self.builder.add_component(gpu.id)

        # RAM 64 ГБ
        ram = self._get_component_by_criteria("RAM", min_price=15000)
        if ram:
            self.builder.add_component(ram.id, quantity=2)  # 2 комплекта

        # Быстрый NVMe SSD
        ssd = self._get_component_by_criteria("SSD", min_price=15000)
        if ssd:
            self.builder.add_component(ssd.id)

        # Дополнительный SSD для проектов
        ssd2 = self._get_component_by_criteria("SSD", min_price=10000, max_price=15000)
        if ssd2 and ssd2.id != (ssd.id if ssd else 0):
            self.builder.add_component(ssd2.id)

        # Большой корпус
        case = self._get_component_by_criteria("Case", min_price=15000)
        if case:
            self.builder.add_component(case.id)

        # Мощный БП 1000W+
        psu = self._get_component_by_criteria("PSU", min_price=15000)
        if psu:
            self.builder.add_component(psu.id)

        # Топовое охлаждение
        cooler = self._get_component_by_criteria("Cooler", min_price=8000)
        if cooler:
            self.builder.add_component(cooler.id)

        return self.builder.get_result()

    def build_custom(self, component_ids: Dict[str, List[Dict]]) -> BuildResult:
        """
        Собрать ПК по пользовательской конфигурации.

        Args:
            component_ids: Словарь {category_code: [{id: int, quantity: int}]}
        """
        self.builder.reset()

        for category_code, items in component_ids.items():
            for item in items:
                comp_id = item.get("id")
                quantity = item.get("quantity", 1)
                if comp_id:
                    self.builder.add_component(comp_id, quantity)

        return self.builder.get_result()