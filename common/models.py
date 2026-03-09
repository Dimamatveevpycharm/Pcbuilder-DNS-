"""
Модели базы данных.
Полная структура для системы сборки ПК.
"""

from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, ForeignKey,
    Text, Boolean, JSON
)
from sqlalchemy.orm import relationship
from flask_login import UserMixin

from common.database import Base

# Московское время (UTC+3)
MOSCOW_TZ = timezone(timedelta(hours=3))


def _now_moscow():
    """Текущее московское время."""
    return datetime.now(MOSCOW_TZ)


# ==================== USERS ====================

class User(Base, UserMixin):
    """Пользователь системы."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="user", nullable=False)

    first_name = Column(String(50), nullable=True)
    last_name = Column(String(50), nullable=True)
    phone = Column(String(20), nullable=True)
    address = Column(Text, nullable=True)

    is_active_user = Column("is_active", Boolean, default=True)
    email_verified = Column(Boolean, default=False)

    created_at = Column(DateTime, default=_now_moscow)
    updated_at = Column(DateTime, default=_now_moscow, onupdate=_now_moscow)
    last_login = Column(DateTime, nullable=True)

    orders = relationship("Order", back_populates="user", cascade="all, delete-orphan")
    builds = relationship("Build", back_populates="user", cascade="all, delete-orphan")
    favorites = relationship("Favorite", back_populates="user", cascade="all, delete-orphan")
    reviews = relationship("Review", back_populates="user", cascade="all, delete-orphan")

    @property
    def full_name(self) -> str:
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.username

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def is_active(self) -> bool:
        return self.is_active_user

    @is_active.setter
    def is_active(self, value: bool):
        self.is_active_user = value

    def get_id(self) -> str:
        return str(self.id)

    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', role='{self.role}')>"


# ==================== CATEGORIES ====================

class Category(Base):
    """Категория компонентов."""
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True)
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    sort_order = Column(Integer, default=0)
    is_required = Column(Boolean, default=True)
    allow_multiple = Column(Boolean, default=False)
    max_quantity = Column(Integer, default=1)

    components = relationship("Component", back_populates="category")

    def __repr__(self):
        return f"<Category(code='{self.code}', name='{self.name}')>"


# ==================== COMPONENTS ====================

class Component(Base):
    """Компонент ПК."""
    __tablename__ = "components"

    id = Column(Integer, primary_key=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)

    name = Column(String(200), nullable=False)
    brand = Column(String(100), nullable=True)
    model = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)

    price = Column(Float, nullable=False)
    stock = Column(Integer, default=0, nullable=False)
    image_url = Column(String(500), nullable=True)
    specs = Column(JSON, nullable=True, default=dict)
    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime, default=_now_moscow)
    updated_at = Column(DateTime, default=_now_moscow, onupdate=_now_moscow)

    category = relationship("Category", back_populates="components")
    build_items = relationship("BuildItem", back_populates="component")
    order_items = relationship("OrderItem", back_populates="component")
    reviews = relationship("Review", back_populates="component")
    favorites = relationship("Favorite", back_populates="component")

    @property
    def category_code(self) -> str:
        return self.category.code if self.category else ""

    @property
    def in_stock(self) -> bool:
        return self.stock > 0

    def get_spec(self, key: str, default=None):
        if self.specs:
            return self.specs.get(key, default)
        return default

    def __repr__(self):
        return f"<Component(id={self.id}, name='{self.name}', stock={self.stock})>"


# ==================== BUILDS ====================

class Build(Base):
    """Сборка ПК (конфигурация)."""
    __tablename__ = "builds"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    build_type = Column(String(20), default="custom")

    is_public = Column(Boolean, default=False)
    is_template = Column(Boolean, default=False)

    total_price = Column(Float, default=0)
    total_tdp = Column(Integer, default=0)

    is_complete = Column(Boolean, default=False)
    compatibility_ok = Column(Boolean, default=True)
    compatibility_notes = Column(JSON, nullable=True)

    created_at = Column(DateTime, default=_now_moscow)
    updated_at = Column(DateTime, default=_now_moscow, onupdate=_now_moscow)

    user = relationship("User", back_populates="builds")
    items = relationship("BuildItem", back_populates="build", cascade="all, delete-orphan")
    orders = relationship("Order", back_populates="build")

    def __repr__(self):
        return f"<Build(id={self.id}, name='{self.name}', type='{self.build_type}')>"


class BuildItem(Base):
    """Компонент в сборке."""
    __tablename__ = "build_items"

    id = Column(Integer, primary_key=True)
    build_id = Column(Integer, ForeignKey("builds.id"), nullable=False)
    component_id = Column(Integer, ForeignKey("components.id"), nullable=False)
    quantity = Column(Integer, default=1, nullable=False)

    build = relationship("Build", back_populates="items")
    component = relationship("Component", back_populates="build_items")

    @property
    def subtotal(self) -> float:
        return self.component.price * self.quantity if self.component else 0

    def __repr__(self):
        return f"<BuildItem(build_id={self.build_id}, component_id={self.component_id}, qty={self.quantity})>"


# ==================== ORDERS ====================

class Order(Base):
    """Заказ."""
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    build_id = Column(Integer, ForeignKey("builds.id"), nullable=True)

    order_number = Column(String(50), unique=True, nullable=False)
    status = Column(String(20), default="pending", nullable=False)

    subtotal = Column(Float, nullable=False)
    assembly_fee = Column(Float, default=0)
    shipping_fee = Column(Float, default=0)
    discount = Column(Float, default=0)
    total_price = Column(Float, nullable=False)

    shipping_address = Column(Text, nullable=True)
    shipping_method = Column(String(50), nullable=True)
    tracking_number = Column(String(100), nullable=True)

    customer_notes = Column(Text, nullable=True)
    admin_notes = Column(Text, nullable=True)

    created_at = Column(DateTime, default=_now_moscow)
    updated_at = Column(DateTime, default=_now_moscow, onupdate=_now_moscow)
    confirmed_at = Column(DateTime, nullable=True)
    paid_at = Column(DateTime, nullable=True)
    shipped_at = Column(DateTime, nullable=True)
    delivered_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="orders")
    build = relationship("Build", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    history = relationship("OrderHistory", back_populates="order", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Order(id={self.id}, number='{self.order_number}', status='{self.status}')>"


class OrderItem(Base):
    """Компонент в заказе."""
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    component_id = Column(Integer, ForeignKey("components.id"), nullable=False)

    component_name = Column(String(200), nullable=False)
    component_category = Column(String(50), nullable=False)
    price = Column(Float, nullable=False)
    quantity = Column(Integer, default=1, nullable=False)

    order = relationship("Order", back_populates="items")
    component = relationship("Component", back_populates="order_items")

    @property
    def subtotal(self) -> float:
        return self.price * self.quantity

    def __repr__(self):
        return f"<OrderItem(order_id={self.order_id}, component='{self.component_name}')>"


class OrderHistory(Base):
    """История изменений заказа."""
    __tablename__ = "order_history"

    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)

    old_status = Column(String(20), nullable=True)
    new_status = Column(String(20), nullable=False)
    comment = Column(Text, nullable=True)

    changed_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    changed_by_name = Column(String(100), nullable=True)

    created_at = Column(DateTime, default=_now_moscow)

    order = relationship("Order", back_populates="history")

    def __repr__(self):
        return f"<OrderHistory(order_id={self.order_id}, {self.old_status} -> {self.new_status})>"


# ==================== REVIEWS & FAVORITES ====================

class Review(Base):
    """Отзыв на компонент."""
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    component_id = Column(Integer, ForeignKey("components.id"), nullable=False)

    rating = Column(Integer, nullable=False)
    title = Column(String(200), nullable=True)
    text = Column(Text, nullable=True)

    is_approved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=_now_moscow)

    user = relationship("User", back_populates="reviews")
    component = relationship("Component", back_populates="reviews")

    def __repr__(self):
        return f"<Review(user_id={self.user_id}, component_id={self.component_id}, rating={self.rating})>"


class Favorite(Base):
    """Избранные компоненты."""
    __tablename__ = "favorites"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    component_id = Column(Integer, ForeignKey("components.id"), nullable=False)
    created_at = Column(DateTime, default=_now_moscow)

    user = relationship("User", back_populates="favorites")
    component = relationship("Component", back_populates="favorites")

    def __repr__(self):
        return f"<Favorite(user_id={self.user_id}, component_id={self.component_id})>"


class Finance(Base):
    """Финансовая операция (доходы/расходы)."""
    __tablename__ = "finances"

    id = Column(Integer, primary_key=True)
    type = Column(String(20), nullable=False)  # "income" или "expense"
    category = Column(String(50), nullable=False)  # "order", "purchase", "salary", "rent"
    amount = Column(Float, nullable=False)
    description = Column(Text, nullable=True)

    # Связь с заказом (для доходов)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=True)

    created_at = Column(DateTime, default=_now_moscow)

    # Связи
    order = relationship("Order", backref="finance_records")

    def __repr__(self):
        return f"<Finance(type='{self.type}', amount={self.amount}, category='{self.category}')>"

class OrderStatusInfo:
    """Информация о статусах заказов."""

    STATUSES = {
        "draft": {"name": "Черновик", "color": "gray", "icon": "📝"},
        "pending": {"name": "Ожидает подтверждения", "color": "yellow", "icon": "⏳"},
        "confirmed": {"name": "Подтверждён", "color": "blue", "icon": "✓"},
        "paid": {"name": "Оплачен", "color": "green", "icon": "💰"},
        "assembling": {"name": "Собирается", "color": "orange", "icon": "🔧"},
        "testing": {"name": "Тестируется", "color": "purple", "icon": "🧪"},
        "shipping": {"name": "Отправлен", "color": "cyan", "icon": "🚚"},
        "delivered": {"name": "Доставлен", "color": "green", "icon": "✅"},
        "cancelled": {"name": "Отменён", "color": "red", "icon": "❌"},
    }

    TRANSITIONS = {
        "draft": ["pending", "cancelled"],
        "pending": ["confirmed", "cancelled"],
        "confirmed": ["paid", "cancelled"],
        "paid": ["assembling", "cancelled"],
        "assembling": ["testing"],
        "testing": ["shipping"],
        "shipping": ["delivered"],
        "delivered": [],
        "cancelled": [],
    }

    @classmethod
    def get_name(cls, status: str) -> str:
        return cls.STATUSES.get(status, {}).get("name", status)

    @classmethod
    def can_transition(cls, from_status: str, to_status: str) -> bool:
        return to_status in cls.TRANSITIONS.get(from_status, [])