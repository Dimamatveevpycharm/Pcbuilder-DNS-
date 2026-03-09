"""
Сервис для работы с заказами.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
import uuid
from sqlalchemy.orm import Session

from common.models import (
    Order, OrderItem, OrderHistory, OrderStatusInfo,
    Build, BuildItem, Component, User, MOSCOW_TZ
)


class OrderService:
    """Сервис управления заказами."""

    def __init__(self, session: Session):
        self.session = session

    def _generate_order_number(self) -> str:
        """Генерация уникального номера заказа."""
        date_part = datetime.now(MOSCOW_TZ).strftime("%Y%m%d")
        unique_part = uuid.uuid4().hex[:6].upper()
        return f"PC-{date_part}-{unique_part}"

    def create_order_from_build(
            self,
            build_id: int,
            user_id: int,
            shipping_address: str = None,
            customer_notes: str = None,
            assembly_fee: float = 3000.0,
            shipping_fee: float = 500.0
    ) -> Order:
        """
        Создать заказ на основе сборки.

        Args:
            build_id: ID сборки
            user_id: ID пользователя
            shipping_address: Адрес доставки
            customer_notes: Комментарий клиента
            assembly_fee: Стоимость сборки
            shipping_fee: Стоимость доставки

        Returns:
            Созданный заказ

        Raises:
            ValueError: Если сборка неполная или товара нет в наличии
        """
        build = self.session.query(Build).filter_by(id=build_id).first()
        if not build:
            raise ValueError("Сборка не найдена")

        if not build.is_complete:
            raise ValueError("Сборка неполная. Добавьте все обязательные компоненты.")

        if not build.compatibility_ok:
            raise ValueError("В сборке есть проблемы совместимости. Исправьте их перед заказом.")

        user = self.session.query(User).filter_by(id=user_id).first()
        if not user:
            raise ValueError("Пользователь не найден")

        # Проверяем наличие всех компонентов
        for item in build.items:
            component = self.session.query(Component).filter_by(
                id=item.component_id
            ).with_for_update().first()

            if component.stock < item.quantity:
                raise ValueError(
                    f"Недостаточно товара '{component.name}' "
                    f"(требуется: {item.quantity}, доступно: {component.stock})"
                )

        # Создаём заказ
        subtotal = build.total_price
        total = subtotal + assembly_fee + shipping_fee

        order = Order(
            user_id=user_id,
            build_id=build_id,
            order_number=self._generate_order_number(),
            status="pending",
            subtotal=subtotal,
            assembly_fee=assembly_fee,
            shipping_fee=shipping_fee,
            discount=0,
            total_price=total,
            shipping_address=shipping_address or user.address,
            customer_notes=customer_notes
        )
        self.session.add(order)
        self.session.flush()

        # Создаём элементы заказа и списываем со склада
        for item in build.items:
            component = self.session.query(Component).filter_by(
                id=item.component_id
            ).with_for_update().first()

            order_item = OrderItem(
                order_id=order.id,
                component_id=component.id,
                component_name=component.name,
                component_category=component.category.code,
                price=component.price,
                quantity=item.quantity
            )
            self.session.add(order_item)

            # Списываем со склада
            component.stock -= item.quantity

        # Добавляем запись в историю
        history = OrderHistory(
            order_id=order.id,
            old_status=None,
            new_status="pending",
            comment="Заказ создан",
            changed_by_id=user_id,
            changed_by_name=user.full_name
        )
        self.session.add(history)
        from common.models import Finance

        # Записываем доход
        finance = Finance(
            type="income",
            category="order",
            amount=total,
            description=f"Заказ {order.order_number}",
            order_id=order.id
        )

        self.session.add(finance)
        self.session.commit()
        self.session.refresh(order)

        return order

    def get_order(self, order_id: int) -> Optional[Order]:
        """Получить заказ по ID."""
        return self.session.query(Order).filter_by(id=order_id).first()

    def get_order_by_number(self, order_number: str) -> Optional[Order]:
        """Получить заказ по номеру."""
        return self.session.query(Order).filter_by(order_number=order_number).first()

    def get_user_orders(self, user_id: int) -> List[Order]:
        """Получить все заказы пользователя."""
        return self.session.query(Order).filter_by(
            user_id=user_id
        ).order_by(Order.created_at.desc()).all()

    def get_all_orders(
            self,
            status: str = None,
            limit: int = 50,
            offset: int = 0
    ) -> List[Order]:
        """Получить все заказы (для админки)."""
        query = self.session.query(Order)

        if status:
            query = query.filter_by(status=status)

        return query.order_by(Order.created_at.desc()).offset(offset).limit(limit).all()

    def get_orders_count(self, status: str = None) -> int:
        """Получить количество заказов."""
        query = self.session.query(Order)
        if status:
            query = query.filter_by(status=status)
        return query.count()

    def update_status(
            self,
            order_id: int,
            new_status: str,
            admin_id: int = None,
            admin_name: str = None,
            comment: str = None
    ) -> Order:
        """
        Обновить статус заказа.

        Args:
            order_id: ID заказа
            new_status: Новый статус
            admin_id: ID админа (кто меняет)
            admin_name: Имя админа
            comment: Комментарий к изменению

        Returns:
            Обновлённый заказ

        Raises:
            ValueError: Если переход статуса недопустим
        """
        order = self.get_order(order_id)
        if not order:
            raise ValueError("Заказ не найден")

        # Проверяем допустимость перехода
        if not OrderStatusInfo.can_transition(order.status, new_status):
            raise ValueError(
                f"Недопустимый переход статуса: {order.status} -> {new_status}"
            )

        old_status = order.status
        order.status = new_status
        order.updated_at = datetime.now(MOSCOW_TZ)

        # Обновляем соответствующие даты
        if new_status == "confirmed":
            order.confirmed_at = datetime.now(MOSCOW_TZ)
        elif new_status == "paid":
            order.paid_at = datetime.now(MOSCOW_TZ)
        elif new_status == "shipping":
            order.shipped_at = datetime.now(MOSCOW_TZ)
        elif new_status == "delivered":
            order.delivered_at = datetime.now(MOSCOW_TZ)
        elif new_status == "cancelled":
            # Возвращаем товары на склад
            self._restore_stock(order)

        # Добавляем запись в историю
        history = OrderHistory(
            order_id=order.id,
            old_status=old_status,
            new_status=new_status,
            comment=comment,
            changed_by_id=admin_id,
            changed_by_name=admin_name or "Система"
        )
        self.session.add(history)

        self.session.commit()
        self.session.refresh(order)

        return order

    def _restore_stock(self, order: Order) -> None:
        for item in order.items:
            component = self.session.query(Component).filter_by(
                id=item.component_id
            ).first()
            if component:
                component.stock += item.quantity

        # Списываем доход при отмене
        from common.models import Finance
        finance = Finance(
            type="expense",
            category="refund",
            amount=order.total_price,
            description=f"Возврат по заказу {order.order_number}",
            order_id=order.id
        )
        self.session.add(finance)

    def cancel_order(
            self,
            order_id: int,
            user_id: int = None,
            reason: str = None
    ) -> Order:
        """Отменить заказ."""
        order = self.get_order(order_id)
        if not order:
            raise ValueError("Заказ не найден")

        # Проверяем права
        if user_id and order.user_id != user_id:
            # Проверяем, админ ли это
            user = self.session.query(User).filter_by(id=user_id).first()
            if not user or not user.is_admin:
                raise ValueError("Нет прав на отмену этого заказа")

        user = self.session.query(User).filter_by(id=user_id).first() if user_id else None

        return self.update_status(
            order_id=order.id,
            new_status="cancelled",
            admin_id=user_id,
            admin_name=user.full_name if user else "Клиент",
            comment=reason or "Заказ отменён"
        )

    def add_tracking_number(self, order_id: int, tracking_number: str) -> Order:
        """Добавить трек-номер к заказу."""
        order = self.get_order(order_id)
        if not order:
            raise ValueError("Заказ не найден")

        order.tracking_number = tracking_number
        order.updated_at = datetime.now(MOSCOW_TZ)
        self.session.commit()

        return order

    def update_admin_notes(self, order_id: int, notes: str) -> Order:
        """Обновить заметки администратора."""
        order = self.get_order(order_id)
        if not order:
            raise ValueError("Заказ не найден")

        order.admin_notes = notes
        order.updated_at = datetime.now(MOSCOW_TZ)
        self.session.commit()

        return order

    def get_order_statistics(self) -> Dict[str, Any]:
        """Получить статистику заказов."""
        from sqlalchemy import func

        stats = {}

        # Количество по статусам
        status_counts = self.session.query(
            Order.status,
            func.count(Order.id)
        ).group_by(Order.status).all()

        stats["by_status"] = {status: count for status, count in status_counts}

        # Общая выручка (только оплаченные)
        revenue = self.session.query(
            func.sum(Order.total_price)
        ).filter(Order.status.in_(["paid", "assembling", "testing", "shipping", "delivered"])).scalar()

        stats["total_revenue"] = revenue or 0

        # Средний чек
        avg_check = self.session.query(
            func.avg(Order.total_price)
        ).filter(Order.status != "cancelled").scalar()

        stats["average_check"] = round(avg_check or 0, 2)

        # Заказы за сегодня
        today = datetime.now(MOSCOW_TZ).date()
        today_orders = self.session.query(Order).filter(
            func.date(Order.created_at) == today
        ).count()

        stats["today_orders"] = today_orders

        return stats