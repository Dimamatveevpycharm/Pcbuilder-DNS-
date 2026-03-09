"""
Конфигурация UI админ-панели.
"""

import customtkinter as ctk

# Тема и цвета
APPEARANCE_MODE = "light"  # "light", "dark", "system"
COLOR_THEME = "blue"       # "blue", "green", "dark-blue"

# Размеры окна
WINDOW_WIDTH = 1400
WINDOW_HEIGHT = 850
MIN_WIDTH = 1200
MIN_HEIGHT = 700

# Цвета
COLORS = {
    "primary": "#2563eb",
    "primary_hover": "#1d4ed8",
    "secondary": "#64748b",
    "success": "#16a34a",
    "warning": "#ca8a04",
    "danger": "#dc2626",
    "info": "#0891b2",
    "bg": "#f8fafc",
    "card": "#ffffff",
    "text": "#1e293b",
    "text_muted": "#64748b",
    "border": "#e2e8f0",
}

# Шрифты
FONTS = {
    "heading_large": ("Segoe UI", 24, "bold"),
    "heading": ("Segoe UI", 18, "bold"),
    "subheading": ("Segoe UI", 14, "bold"),
    "body": ("Segoe UI", 13),
    "body_bold": ("Segoe UI", 13, "bold"),
    "small": ("Segoe UI", 11),
    "small_bold": ("Segoe UI", 11, "bold"),
}

# Статусы заказов
ORDER_STATUSES = {
    "pending": {"name": "Ожидает", "color": "#ca8a04"},
    "confirmed": {"name": "Подтверждён", "color": "#2563eb"},
    "paid": {"name": "Оплачен", "color": "#16a34a"},
    "assembling": {"name": "Сборка", "color": "#9333ea"},
    "testing": {"name": "Тестирование", "color": "#7c3aed"},
    "shipping": {"name": "Доставка", "color": "#0891b2"},
    "delivered": {"name": "Доставлен", "color": "#16a34a"},
    "cancelled": {"name": "Отменён", "color": "#dc2626"},
}

# Категории компонентов
COMPONENT_CATEGORIES = [
    ("CPU", "Процессоры"),
    ("Motherboard", "Материнские платы"),
    ("RAM", "Оперативная память"),
    ("GPU", "Видеокарты"),
    ("SSD", "SSD накопители"),
    ("HDD", "HDD накопители"),
    ("PSU", "Блоки питания"),
    ("Case", "Корпуса"),
    ("Cooler", "Охлаждение"),
    ("Fan", "Вентиляторы"),
]


def setup_appearance():
    """Настройка внешнего вида приложения."""
    ctk.set_appearance_mode(APPEARANCE_MODE)
    ctk.set_default_color_theme(COLOR_THEME)