"""
Дашборд админ-панели.
"""

import customtkinter as ctk
from datetime import datetime, timedelta

from admin_panel.config import COLORS, FONTS, ORDER_STATUSES
from admin_panel.widgets import StatCard
from common.database import get_session
from common.models import Order, User, Component, Build
from common.services.order_service import OrderService


class DashboardView(ctk.CTkFrame):
    """Главный дашборд."""

    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")

        self.app = app
        self.session = get_session()
        self.order_service = OrderService(self.session)

        self._create_ui()
        self._load_data()

    def _create_ui(self):
        """Создание интерфейса."""
        # Заголовок
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(30, 20))

        ctk.CTkLabel(
            header,
            text="Дашборд",
            font=FONTS["heading_large"]
        ).pack(side="left")

        ctk.CTkLabel(
            header,
            text=f"Добро пожаловать, {self.app.current_user.username}!",
            font=FONTS["body"],
            text_color=COLORS["text_muted"]
        ).pack(side="right")

        # Статистика
        stats_frame = ctk.CTkFrame(self, fg_color="transparent")
        stats_frame.pack(fill="x", padx=30, pady=(0, 20))

        # Сетка статистики
        for i in range(4):
            stats_frame.grid_columnconfigure(i, weight=1)

        self.stat_orders = StatCard(
            stats_frame,
            title="Заказов сегодня",
            value="0",
            icon="📦",
            color=COLORS["primary"]
        )
        self.stat_orders.grid(row=0, column=0, padx=(0, 10), sticky="nsew")

        self.stat_pending = StatCard(
            stats_frame,
            title="Ожидают обработки",
            value="0",
            icon="⏳",
            color=COLORS["warning"]
        )
        self.stat_pending.grid(row=0, column=1, padx=10, sticky="nsew")

        self.stat_revenue = StatCard(
            stats_frame,
            title="Выручка",
            value="0 ₽",
            icon="💰",
            color=COLORS["success"]
        )
        self.stat_revenue.grid(row=0, column=2, padx=10, sticky="nsew")

        self.stat_users = StatCard(
            stats_frame,
            title="Пользователей",
            value="0",
            icon="👥",
            color=COLORS["info"]
        )
        self.stat_users.grid(row=0, column=3, padx=(10, 0), sticky="nsew")

        # Основной контент
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=30, pady=(0, 30))

        content.grid_columnconfigure(0, weight=2)
        content.grid_columnconfigure(1, weight=1)
        content.grid_rowconfigure(0, weight=1)

        # Последние заказы
        orders_card = ctk.CTkFrame(content, fg_color=COLORS["card"], corner_radius=12)
        orders_card.grid(row=0, column=0, padx=(0, 10), sticky="nsew")

        ctk.CTkLabel(
            orders_card,
            text="Последние заказы",
            font=FONTS["subheading"]
        ).pack(anchor="w", padx=20, pady=(20, 15))

        self.orders_list = ctk.CTkScrollableFrame(
            orders_card,
            fg_color="transparent"
        )
        self.orders_list.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        # Статистика по статусам
        status_card = ctk.CTkFrame(content, fg_color=COLORS["card"], corner_radius=12)
        status_card.grid(row=0, column=1, padx=(10, 0), sticky="nsew")

        ctk.CTkLabel(
            status_card,
            text="Заказы по статусам",
            font=FONTS["subheading"]
        ).pack(anchor="w", padx=20, pady=(20, 15))

        self.status_list = ctk.CTkFrame(status_card, fg_color="transparent")
        self.status_list.pack(fill="both", expand=True, padx=20, pady=(0, 20))

    def _load_data(self):
        """Загрузка данных."""
        try:
            # Статистика
            stats = self.order_service.get_order_statistics()

            # Обновляем карточки
            self.stat_orders.winfo_children()[2].configure(
                text=str(stats.get("today_orders", 0))
            )
            self.stat_pending.winfo_children()[2].configure(
                text=str(stats.get("by_status", {}).get("pending", 0))
            )

            revenue = stats.get("total_revenue", 0)
            self.stat_revenue.winfo_children()[2].configure(
                text=f"{revenue:,.0f} ₽".replace(",", " ")
            )

            users_count = self.session.query(User).count()
            self.stat_users.winfo_children()[2].configure(text=str(users_count))

            # Последние заказы
            orders = self.order_service.get_all_orders(limit=10)
            self._display_orders(orders)

            # Статусы
            self._display_status_stats(stats.get("by_status", {}))

        except Exception as e:
            print(f"Ошибка загрузки данных: {e}")

    def _display_orders(self, orders):
        """Отображение списка заказов."""
        for widget in self.orders_list.winfo_children():
            widget.destroy()

        if not orders:
            ctk.CTkLabel(
                self.orders_list,
                text="Нет заказов",
                font=FONTS["body"],
                text_color=COLORS["text_muted"]
            ).pack(pady=20)
            return

        for order in orders:
            row = ctk.CTkFrame(self.orders_list, fg_color=COLORS["bg"], corner_radius=8)
            row.pack(fill="x", pady=3)

            # Номер заказа
            ctk.CTkLabel(
                row,
                text=f"#{order.order_number}",
                font=FONTS["body_bold"],
                width=180
            ).pack(side="left", padx=15, pady=10)

            # Статус
            status_info = ORDER_STATUSES.get(order.status, {})
            status_frame = ctk.CTkFrame(
                row,
                fg_color=status_info.get("color", COLORS["secondary"]),
                corner_radius=4
            )
            status_frame.pack(side="left", padx=10)

            ctk.CTkLabel(
                status_frame,
                text=status_info.get("name", order.status),
                font=FONTS["small_bold"],
                text_color="white"
            ).pack(padx=8, pady=2)

            # Сумма
            ctk.CTkLabel(
                row,
                text=f"{order.total_price:,.0f} ₽".replace(",", " "),
                font=FONTS["body_bold"],
                text_color=COLORS["primary"]
            ).pack(side="right", padx=15)

            # Дата
            ctk.CTkLabel(
                row,
                text=order.created_at.strftime("%d.%m.%Y %H:%M"),
                font=FONTS["small"],
                text_color=COLORS["text_muted"]
            ).pack(side="right", padx=10)

    def _display_status_stats(self, status_counts: dict):
        """Отображение статистики по статусам."""
        for widget in self.status_list.winfo_children():
            widget.destroy()

        for status, count in status_counts.items():
            if count == 0:
                continue

            status_info = ORDER_STATUSES.get(status, {})

            row = ctk.CTkFrame(self.status_list, fg_color="transparent")
            row.pack(fill="x", pady=5)

            # Индикатор цвета
            color_dot = ctk.CTkFrame(
                row,
                width=12,
                height=12,
                fg_color=status_info.get("color", COLORS["secondary"]),
                corner_radius=6
            )
            color_dot.pack(side="left")

            # Название
            ctk.CTkLabel(
                row,
                text=status_info.get("name", status),
                font=FONTS["body"]
            ).pack(side="left", padx=(10, 0))

            # Количество
            ctk.CTkLabel(
                row,
                text=str(count),
                font=FONTS["body_bold"],
                text_color=COLORS["text_muted"]
            ).pack(side="right")