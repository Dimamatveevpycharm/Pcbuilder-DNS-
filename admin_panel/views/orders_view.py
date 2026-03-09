"""
Управление заказами.
"""

import customtkinter as ctk
from datetime import datetime

from admin_panel.config import COLORS, FONTS, ORDER_STATUSES
from admin_panel.widgets import Toast, ConfirmDialog, SearchEntry
from common.database import get_session
from common.models import Order, OrderHistory, OrderStatusInfo
from common.services.order_service import OrderService


class OrdersView(ctk.CTkFrame):
    """Управление заказами."""

    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")

        self.app = app
        self.session = get_session()
        self.order_service = OrderService(self.session)
        self.selected_status = None

        self._create_ui()
        self._load_orders()

    def _create_ui(self):
        """Создание интерфейса."""
        # Заголовок
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(30, 20))

        ctk.CTkLabel(
            header,
            text="Управление заказами",
            font=FONTS["heading_large"]
        ).pack(side="left")

        # Фильтры
        filters = ctk.CTkFrame(self, fg_color="transparent")
        filters.pack(fill="x", padx=30, pady=(0, 15))

        # Фильтр по статусу
        ctk.CTkLabel(filters, text="Статус:", font=FONTS["body"]).pack(side="left")

        status_values = ["Все"] + [info["name"] for info in ORDER_STATUSES.values()]
        self.status_filter = ctk.CTkOptionMenu(
            filters,
            values=status_values,
            command=self._filter_by_status,
            width=150
        )
        self.status_filter.pack(side="left", padx=(10, 20))

        # Поиск
        self.search = SearchEntry(filters, placeholder="Поиск по номеру заказа...", on_search=self._search)
        self.search.pack(side="left", fill="x", expand=True, padx=(0, 20))

        # Обновить
        ctk.CTkButton(
            filters,
            text="🔄 Обновить",
            font=FONTS["body"],
            width=100,
            command=self._load_orders
        ).pack(side="right")

        # Таблица заказов
        self.orders_frame = ctk.CTkFrame(self, fg_color=COLORS["card"], corner_radius=12)
        self.orders_frame.pack(fill="both", expand=True, padx=30, pady=(0, 30))

        self.orders_list = ctk.CTkScrollableFrame(self.orders_frame, fg_color="transparent")
        self.orders_list.pack(fill="both", expand=True, padx=15, pady=15)

    def _load_orders(self, status: str = None, search: str = None):
        """Загрузка заказов."""
        for widget in self.orders_list.winfo_children():
            widget.destroy()

        query = self.session.query(Order)

        if status and status != "Все":
            # Находим код статуса по имени
            for code, info in ORDER_STATUSES.items():
                if info["name"] == status:
                    query = query.filter_by(status=code)
                    break

        if search:
            query = query.filter(Order.order_number.ilike(f"%{search}%"))

        orders = query.order_by(Order.created_at.desc()).limit(100).all()

        if not orders:
            ctk.CTkLabel(
                self.orders_list,
                text="Нет заказов",
                font=FONTS["body"],
                text_color=COLORS["text_muted"]
            ).pack(pady=40)
            return

        # Заголовок таблицы
        header = ctk.CTkFrame(self.orders_list, fg_color=COLORS["bg"], corner_radius=0)
        header.pack(fill="x", pady=(0, 5))

        headers = [("№ Заказа", 160), ("Клиент", 150), ("Статус", 130), ("Сумма", 120), ("Дата", 140), ("", 120)]
        for title, width in headers:
            ctk.CTkLabel(
                header,
                text=title,
                font=FONTS["small_bold"],
                text_color=COLORS["text_muted"],
                width=width,
                anchor="w"
            ).pack(side="left", padx=10, pady=8)

        for order in orders:
            self._create_order_row(order)

    def _create_order_row(self, order: Order):
        """Создание строки заказа."""
        row = ctk.CTkFrame(self.orders_list, fg_color=COLORS["card"], corner_radius=6)
        row.pack(fill="x", pady=2)

        # Номер заказа
        ctk.CTkLabel(
            row,
            text=f"#{order.order_number}",
            font=FONTS["body_bold"],
            width=160,
            anchor="w"
        ).pack(side="left", padx=10, pady=12)

        # Клиент
        client_name = order.user.username if order.user else "Гость"
        ctk.CTkLabel(
            row,
            text=client_name,
            font=FONTS["body"],
            width=150,
            anchor="w"
        ).pack(side="left", padx=10)

        # Статус
        status_info = ORDER_STATUSES.get(order.status, {"name": order.status, "color": COLORS["secondary"]})
        status_frame = ctk.CTkFrame(row, fg_color=status_info["color"], corner_radius=4)
        status_frame.pack(side="left", padx=10)

        ctk.CTkLabel(
            status_frame,
            text=status_info["name"],
            font=FONTS["small_bold"],
            text_color="white"
        ).pack(padx=10, pady=3)

        # Сумма
        ctk.CTkLabel(
            row,
            text=f"{order.total_price:,.0f} ₽".replace(",", " "),
            font=FONTS["body_bold"],
            text_color=COLORS["primary"],
            width=120,
            anchor="w"
        ).pack(side="left", padx=10)

        # Дата
        ctk.CTkLabel(
            row,
            text=order.created_at.strftime("%d.%m.%Y %H:%M"),
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
            width=140,
            anchor="w"
        ).pack(side="left", padx=10)

        # Кнопки действий
        actions = ctk.CTkFrame(row, fg_color="transparent")
        actions.pack(side="right", padx=10)

        ctk.CTkButton(
            actions,
            text="👁️",
            font=FONTS["body"],
            width=32,
            height=32,
            fg_color="transparent",
            hover_color=COLORS["bg"],
            command=lambda o=order: self._show_order_details(o)
        ).pack(side="left", padx=2)

        ctk.CTkButton(
            actions,
            text="✏️",
            font=FONTS["body"],
            width=32,
            height=32,
            fg_color="transparent",
            hover_color=COLORS["bg"],
            command=lambda o=order: self._show_status_dialog(o)
        ).pack(side="left", padx=2)

    def _filter_by_status(self, status: str):
        """Фильтрация по статусу."""
        self._load_orders(status=status, search=self.search.get())

    def _search(self, query: str):
        """Поиск."""
        self._load_orders(status=self.status_filter.get(), search=query)

    def _show_order_details(self, order: Order):
        """Показать детали заказа."""
        dialog = ctk.CTkToplevel(self)
        dialog.title(f"Заказ #{order.order_number}")
        dialog.geometry("600x700")
        dialog.transient(self.app)
        dialog.grab_set()

        # Центрирование
        dialog.update_idletasks()
        x = self.app.winfo_rootx() + (self.app.winfo_width() - 600) // 2
        y = self.app.winfo_rooty() + (self.app.winfo_height() - 700) // 2
        dialog.geometry(f"+{x}+{y}")

        content = ctk.CTkScrollableFrame(dialog, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=30, pady=20)

        # Заголовок
        header_frame = ctk.CTkFrame(content, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 20))

        ctk.CTkLabel(
            header_frame,
            text=f"Заказ #{order.order_number}",
            font=FONTS["heading"]
        ).pack(side="left")

        status_info = ORDER_STATUSES.get(order.status, {"name": order.status, "color": COLORS["secondary"]})
        status_frame = ctk.CTkFrame(header_frame, fg_color=status_info["color"], corner_radius=4)
        status_frame.pack(side="right")

        ctk.CTkLabel(
            status_frame,
            text=status_info["name"],
            font=FONTS["body_bold"],
            text_color="white"
        ).pack(padx=12, pady=4)

        # Информация
        info_frame = ctk.CTkFrame(content, fg_color=COLORS["bg"], corner_radius=8)
        info_frame.pack(fill="x", pady=(0, 15))

        info_data = [
            ("Клиент", order.user.username if order.user else "Гость"),
            ("Email", order.user.email if order.user else "-"),
            ("Телефон", order.user.phone if order.user and order.user.phone else "-"),
            ("Дата заказа", order.created_at.strftime("%d.%m.%Y %H:%M")),
            ("Адрес доставки", order.shipping_address or "-"),
        ]

        if order.tracking_number:
            info_data.append(("Трек-номер", order.tracking_number))

        for label, value in info_data:
            row = ctk.CTkFrame(info_frame, fg_color="transparent")
            row.pack(fill="x", padx=15, pady=5)

            ctk.CTkLabel(
                row,
                text=label + ":",
                font=FONTS["body"],
                text_color=COLORS["text_muted"],
                width=120,
                anchor="w"
            ).pack(side="left")

            ctk.CTkLabel(
                row,
                text=value,
                font=FONTS["body"],
                anchor="w"
            ).pack(side="left", fill="x", expand=True)

        # Состав заказа
        ctk.CTkLabel(
            content,
            text="Состав заказа",
            font=FONTS["subheading"]
        ).pack(anchor="w", pady=(15, 10))

        items_frame = ctk.CTkFrame(content, fg_color=COLORS["bg"], corner_radius=8)
        items_frame.pack(fill="x", pady=(0, 15))

        for item in order.items:
            item_row = ctk.CTkFrame(items_frame, fg_color="transparent")
            item_row.pack(fill="x", padx=15, pady=5)

            ctk.CTkLabel(
                item_row,
                text=f"[{item.component_category}]",
                font=FONTS["small"],
                text_color=COLORS["text_muted"],
                width=100,
                anchor="w"
            ).pack(side="left")

            ctk.CTkLabel(
                item_row,
                text=item.component_name,
                font=FONTS["body"],
                anchor="w"
            ).pack(side="left", fill="x", expand=True)

            ctk.CTkLabel(
                item_row,
                text=f"× {item.quantity}",
                font=FONTS["body"],
                text_color=COLORS["text_muted"],
                width=50
            ).pack(side="left")

            ctk.CTkLabel(
                item_row,
                text=f"{item.price * item.quantity:,.0f} ₽".replace(",", " "),
                font=FONTS["body_bold"],
                width=100,
                anchor="e"
            ).pack(side="right")

        # Итого
        totals_frame = ctk.CTkFrame(content, fg_color=COLORS["card"], corner_radius=8)
        totals_frame.pack(fill="x", pady=(0, 15))

        totals = [
            ("Компоненты", order.subtotal),
            ("Сборка", order.assembly_fee),
            ("Доставка", order.shipping_fee),
        ]

        if order.discount > 0:
            totals.append(("Скидка", -order.discount))

        totals.append(("ИТОГО", order.total_price))

        for label, value in totals:
            row = ctk.CTkFrame(totals_frame, fg_color="transparent")
            row.pack(fill="x", padx=15, pady=3)

            is_total = label == "ИТОГО"

            ctk.CTkLabel(
                row,
                text=label,
                font=FONTS["body_bold"] if is_total else FONTS["body"]
            ).pack(side="left")

            ctk.CTkLabel(
                row,
                text=f"{value:,.0f} ₽".replace(",", " "),
                font=FONTS["body_bold"] if is_total else FONTS["body"],
                text_color=COLORS["primary"] if is_total else COLORS["text"]
            ).pack(side="right")

        # История
        if order.history:
            ctk.CTkLabel(
                content,
                text="История",
                font=FONTS["subheading"]
            ).pack(anchor="w", pady=(15, 10))

            history_frame = ctk.CTkFrame(content, fg_color=COLORS["bg"], corner_radius=8)
            history_frame.pack(fill="x")

            for record in reversed(order.history):
                h_row = ctk.CTkFrame(history_frame, fg_color="transparent")
                h_row.pack(fill="x", padx=15, pady=5)

                ctk.CTkLabel(
                    h_row,
                    text=record.created_at.strftime("%d.%m.%Y %H:%M"),
                    font=FONTS["small"],
                    text_color=COLORS["text_muted"],
                    width=120,
                    anchor="w"
                ).pack(side="left")

                status_text = OrderStatusInfo.get_name(record.new_status)
                ctk.CTkLabel(
                    h_row,
                    text=status_text,
                    font=FONTS["body_bold"],
                    anchor="w"
                ).pack(side="left")

                if record.comment:
                    ctk.CTkLabel(
                        h_row,
                        text=f"— {record.comment}",
                        font=FONTS["small"],
                        text_color=COLORS["text_muted"],
                        anchor="w"
                    ).pack(side="left", padx=(10, 0))

        # Кнопка закрытия
        ctk.CTkButton(
            content,
            text="Закрыть",
            font=FONTS["body"],
            fg_color="transparent",
            border_width=1,
            border_color=COLORS["border"],
            text_color=COLORS["text"],
            hover_color=COLORS["bg"],
            command=dialog.destroy
        ).pack(pady=(20, 0))

    def _show_status_dialog(self, order: Order):
        """Диалог изменения статуса."""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Изменить статус")
        dialog.geometry("400x350")
        dialog.transient(self.app)
        dialog.grab_set()

        # Центрирование
        dialog.update_idletasks()
        x = self.app.winfo_rootx() + (self.app.winfo_width() - 400) // 2
        y = self.app.winfo_rooty() + (self.app.winfo_height() - 350) // 2
        dialog.geometry(f"+{x}+{y}")

        content = ctk.CTkFrame(dialog, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=30, pady=20)

        ctk.CTkLabel(
            content,
            text=f"Заказ #{order.order_number}",
            font=FONTS["heading"]
        ).pack(pady=(0, 20))

        # Текущий статус
        current_info = ORDER_STATUSES.get(order.status, {})
        ctk.CTkLabel(
            content,
            text=f"Текущий статус: {current_info.get('name', order.status)}",
            font=FONTS["body"]
        ).pack(pady=(0, 15))

        # Доступные переходы
        available = OrderStatusInfo.TRANSITIONS.get(order.status, [])

        if not available:
            ctk.CTkLabel(
                content,
                text="Изменение статуса недоступно",
                font=FONTS["body"],
                text_color=COLORS["text_muted"]
            ).pack(pady=20)
        else:
            ctk.CTkLabel(content, text="Новый статус:", font=FONTS["small_bold"]).pack(anchor="w", pady=(0, 5))

            status_names = [ORDER_STATUSES.get(s, {}).get("name", s) for s in available]
            status_map = {ORDER_STATUSES.get(s, {}).get("name", s): s for s in available}

            status_var = ctk.StringVar(value=status_names[0] if status_names else "")
            ctk.CTkOptionMenu(
                content,
                values=status_names,
                variable=status_var,
                width=340
            ).pack(pady=(0, 15))

            # Комментарий
            ctk.CTkLabel(content, text="Комментарий:", font=FONTS["small_bold"]).pack(anchor="w", pady=(0, 5))
            comment_entry = ctk.CTkEntry(content, width=340)
            comment_entry.pack(pady=(0, 15))

            # Трек-номер (для статуса shipping)
            track_frame = ctk.CTkFrame(content, fg_color="transparent")
            track_entry = None

            if "shipping" in available:
                ctk.CTkLabel(track_frame, text="Трек-номер:", font=FONTS["small_bold"]).pack(anchor="w", pady=(0, 5))
                track_entry = ctk.CTkEntry(track_frame, width=340)
                track_entry.pack()
                if order.tracking_number:
                    track_entry.insert(0, order.tracking_number)

            def update_track_visibility(*args):
                if status_map.get(status_var.get()) == "shipping":
                    track_frame.pack(pady=(0, 15))
                else:
                    track_frame.pack_forget()

            status_var.trace("w", update_track_visibility)
            update_track_visibility()

            def save():
                try:
                    new_status = status_map.get(status_var.get())
                    if not new_status:
                        return

                    # Обновляем трек-номер если нужно
                    if new_status == "shipping" and track_entry:
                        order.tracking_number = track_entry.get().strip() or None

                    self.order_service.update_status(
                        order_id=order.id,
                        new_status=new_status,
                        admin_id=self.app.current_user.id,
                        admin_name=self.app.current_user.full_name,
                        comment=comment_entry.get().strip() or None
                    )

                    dialog.destroy()
                    self._load_orders()
                    Toast(self.app, "Статус обновлён", "success")

                except Exception as e:
                    Toast(self.app, f"Ошибка: {e}", "error")

            # Кнопки
            btn_frame = ctk.CTkFrame(content, fg_color="transparent")
            btn_frame.pack(fill="x", pady=(20, 0))

            ctk.CTkButton(
                btn_frame,
                text="Отмена",
                font=FONTS["body"],
                fg_color="transparent",
                border_width=1,
                border_color=COLORS["border"],
                text_color=COLORS["text"],
                hover_color=COLORS["bg"],
                command=dialog.destroy
            ).pack(side="left", expand=True, padx=(0, 10))

            ctk.CTkButton(
                btn_frame,
                text="Сохранить",
                font=FONTS["body_bold"],
                command=save
            ).pack(side="left", expand=True)