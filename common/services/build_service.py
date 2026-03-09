"""
Сервис для работы со сборками (конфигурациями ПК).
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import or_

from common.models import (
    Build, BuildItem, Component, Category, User, MOSCOW_TZ
)
from common.services.compatibility import CompatibilityChecker, CompatibilityIssue


class BuildService:
    """Сервис управления сборками."""

    def __init__(self, session: Session):
        self.session = session
        self.compatibility_checker = CompatibilityChecker(session)

    def create_build(
            self,
            user_id: Optional[int],
            name: str,
            build_type: str = "custom",
            is_template: bool = False,
            description: str = ""
    ) -> Build:
        """Создать новую сборку."""
        build = Build(
            user_id=user_id,
            name=name,
            build_type=build_type,
            is_template=is_template,
            description=description,
            is_public=is_template
        )
        self.session.add(build)
        self.session.commit()
        self.session.refresh(build)
        return build

    def get_build(self, build_id: int) -> Optional[Build]:
        """Получить сборку по ID."""
        return self.session.query(Build).filter_by(id=build_id).first()

    def get_user_builds(self, user_id: int) -> List[Build]:
        """Получить все сборки пользователя."""
        return self.session.query(Build).filter_by(
            user_id=user_id
        ).order_by(Build.updated_at.desc()).all()

    def get_templates(self) -> List[Build]:
        """Получить все шаблоны сборок."""
        return self.session.query(Build).filter_by(
            is_template=True
        ).order_by(Build.build_type, Build.name).all()

    def get_public_builds(self, limit: int = 20) -> List[Build]:
        """Получить публичные сборки."""
        return self.session.query(Build).filter_by(
            is_public=True,
            is_complete=True
        ).order_by(Build.created_at.desc()).limit(limit).all()

    def add_component(
            self,
            build_id: int,
            component_id: int,
            quantity: int = 1
    ) -> BuildItem:
        """
        Добавить компонент в сборку.

        Raises:
            ValueError: Если компонент/сборка не найдены или нет в наличии
        """
        build = self.get_build(build_id)
        if not build:
            raise ValueError(f"Сборка с ID {build_id} не найдена")

        component = self.session.query(Component).filter_by(
            id=component_id,
            is_active=True
        ).first()

        if not component:
            raise ValueError(f"Компонент с ID {component_id} не найден")

        if component.stock < quantity:
            raise ValueError(
                f"Недостаточно товара '{component.name}' "
                f"(требуется: {quantity}, доступно: {component.stock})"
            )

        category = component.category

        # Если категория не допускает множественный выбор — удаляем старый
        if not category.allow_multiple:
            existing = self.session.query(BuildItem).join(Component).join(Category).filter(
                BuildItem.build_id == build_id,
                Category.id == category.id
            ).all()
            for item in existing:
                self.session.delete(item)

        # Проверяем, есть ли уже такой компонент
        existing_item = self.session.query(BuildItem).filter_by(
            build_id=build_id,
            component_id=component_id
        ).first()

        if existing_item:
            # Проверяем лимит
            new_qty = existing_item.quantity + quantity
            if new_qty > category.max_quantity:
                raise ValueError(
                    f"Превышен лимит для категории '{category.name}' "
                    f"(макс: {category.max_quantity})"
                )
            existing_item.quantity = new_qty
            item = existing_item
        else:
            # Проверяем общее количество в категории
            if category.allow_multiple:
                total_in_category = self.session.query(BuildItem).join(Component).filter(
                    BuildItem.build_id == build_id,
                    Component.category_id == category.id
                ).count()
                if total_in_category >= category.max_quantity:
                    raise ValueError(
                        f"Достигнут лимит компонентов в категории '{category.name}'"
                    )

            item = BuildItem(
                build_id=build_id,
                component_id=component_id,
                quantity=quantity
            )
            self.session.add(item)

        self.session.commit()

        # Обновляем сборку
        self._update_build_stats(build)

        return item

    def remove_component(self, build_id: int, component_id: int) -> bool:
        """Удалить компонент из сборки."""
        item = self.session.query(BuildItem).filter_by(
            build_id=build_id,
            component_id=component_id
        ).first()

        if not item:
            return False

        build = self.get_build(build_id)
        self.session.delete(item)
        self.session.commit()

        # Обновляем сборку
        self._update_build_stats(build)

        return True

    def update_component_quantity(
            self,
            build_id: int,
            component_id: int,
            quantity: int
    ) -> bool:
        """Изменить количество компонента."""
        if quantity <= 0:
            return self.remove_component(build_id, component_id)

        item = self.session.query(BuildItem).filter_by(
            build_id=build_id,
            component_id=component_id
        ).first()

        if not item:
            return False

        component = item.component
        category = component.category

        if quantity > category.max_quantity:
            raise ValueError(f"Превышен лимит (макс: {category.max_quantity})")

        if quantity > component.stock:
            raise ValueError(f"Недостаточно товара на складе")

        item.quantity = quantity
        self.session.commit()

        build = self.get_build(build_id)
        self._update_build_stats(build)

        return True

    def _update_build_stats(self, build: Build) -> None:
        """Обновить статистику сборки."""
        total_price = 0
        total_tdp = 0
        categories_present = set()

        for item in build.items:
            comp = item.component
            total_price += comp.price * item.quantity
            total_tdp += comp.get_spec("tdp", 0) * item.quantity
            categories_present.add(comp.category.code)

        build.total_price = total_price
        build.total_tdp = total_tdp

        # Проверяем полноту сборки
        required_categories = self.session.query(Category).filter_by(
            is_required=True
        ).all()
        required_codes = {c.code for c in required_categories}

        # GPU не обязательна если есть встроенная графика
        if "GPU" in required_codes:
            required_codes.discard("GPU")

        build.is_complete = required_codes.issubset(categories_present)

        # Проверяем совместимость
        issues = self.compatibility_checker.check_build(build)
        build.compatibility_ok = not any(i.level == "error" for i in issues)
        build.compatibility_notes = [
            {"level": i.level, "category": i.category, "message": i.message}
            for i in issues
        ]

        build.updated_at = datetime.now(MOSCOW_TZ)
        self.session.commit()

    def check_compatibility(self, build_id: int) -> List[CompatibilityIssue]:
        """Проверить совместимость сборки."""
        build = self.get_build(build_id)
        if not build:
            return []
        return self.compatibility_checker.check_build(build)

    def clone_build(self, build_id: int, user_id: int, new_name: str = None) -> Build:
        """Клонировать сборку (например, из шаблона)."""
        original = self.get_build(build_id)
        if not original:
            raise ValueError("Сборка не найдена")

        new_build = Build(
            user_id=user_id,
            name=new_name or f"Копия: {original.name}",
            description=original.description,
            build_type=original.build_type if not original.is_template else "custom",
            is_template=False,
            is_public=False
        )
        self.session.add(new_build)
        self.session.flush()

        # Копируем компоненты
        for item in original.items:
            new_item = BuildItem(
                build_id=new_build.id,
                component_id=item.component_id,
                quantity=item.quantity
            )
            self.session.add(new_item)

        self.session.commit()
        self._update_build_stats(new_build)

        return new_build

    def delete_build(self, build_id: int, user_id: int = None) -> bool:
        """Удалить сборку."""
        build = self.get_build(build_id)
        if not build:
            return False

        # Проверяем права (если указан user_id)
        if user_id and build.user_id != user_id:
            raise ValueError("Нет прав на удаление этой сборки")

        # Проверяем, нет ли связанных заказов
        if build.orders:
            raise ValueError("Невозможно удалить сборку с существующими заказами")

        self.session.delete(build)
        self.session.commit()
        return True