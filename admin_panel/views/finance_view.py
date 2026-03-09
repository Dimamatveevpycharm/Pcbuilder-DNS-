"""
Управление финансами.
"""

import customtkinter as ctk
from datetime import datetime

from admin_panel.config import COLORS, FONTS
from common.database import get_session
from common.models import Finance, Order
from sqlalchemy import func


class FinanceView(ctk.CTkFrame):
    """Просмотр финансовых операций."""

    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")

        self.app = app
        self.session = get_session()

        self._create_ui()
        self._load_data()

    def _create_ui(self):
        """Создание интерфейса."""
        # Заголовок
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(30, 20))

        ctk.CTkLabel(
            header,
            text="Финансы",
            font=FONTS["heading_large"]
        ).pack(side="left")

        # Статистика
        stats_frame = ctk.CTkFrame(self, fg_color="transparent")
        stats_frame.pack(fill="x", padx=30, pady=(0, 20))

        for i in range(4):
            stats_frame.grid_columnconfigure(i, weight=1)

        # Карточка доходов
        self.income_card = self._create_stat_card(
            stats_frame, "💰 Доходы", "0 ₽", COLORS.get("success", "#22C55E"), 0
        )

        # Карточка расходов
        self.expense_card = self._create_stat_card(
            stats_frame, "📉 Расходы", "0 ₽", COLORS.get("danger", "#EF4444"), 1
        )

        # Карточка прибыли
        self.profit_card = self._create_stat_card(
            stats_frame, "📊 Прибыль", "0 ₽", COLORS.get("primary", "#3B82F6"), 2
        )

        # Карточка операций
        self.count_card = self._create_stat_card(
            stats_frame, "📋 Операций", "0", COLORS.get("info", "#06B6D4"), 3
        )

        # Фильтры
        filters = ctk.CTkFrame(self, fg_color="transparent")
        filters.pack(fill="x", padx=30, pady=(0, 15))

        ctk.CTkLabel(filters, text="Тип:", font=FONTS["body"]).pack(side="left")

        self.type_filter = ctk.CTkOptionMenu(
            filters,
            values=["Все", "Доходы", "Расходы"],
            command=self._filter_changed,
            width=150
        )
        self.type_filter.pack(side="left", padx=(10, 20))

        # Обновить
        ctk.CTkButton(
            filters,
            text="🔄 Обновить",
            font=FONTS["body"],
            width=100,
            command=self._load_data
        ).pack(side="right")

        # Таблица
        self.table_frame = ctk.CTkFrame(self, fg_color=COLORS["card"], corner_radius=12)
        self.table_frame.pack(fill="both", expand=True, padx=30, pady=(0, 30))

        self.table_list = ctk.CTkScrollableFrame(self.table_frame, fg_color="transparent")
        self.table_list.pack(fill="both", expand=True, padx=15, pady=15)

    def _create_stat_card(self, parent, title, value, color, column):
        """Создать карточку статистики."""
        card = ctk.CTkFrame(parent, fg_color=COLORS["card"], corner_radius=12)
        card.grid(row=0, column=column, padx=5, sticky="nsew")

        ctk.CTkLabel(
            card,
            text=title,
            font=FONTS["small"],
            text_color=COLORS["text_muted"]
        ).pack(anchor="w", padx=15, pady=(15, 5))

        value_label = ctk.CTkLabel(
            card,
            text=value,
            font=FONTS["heading"],
            text_color=color
        )
        value_label.pack(anchor="w", padx=15, pady=(0, 15))

        return value_label

    def _load_data(self, type_filter=None):
        """Загрузка данных."""
        try:
            # Статистика
            total_income = self.session.query(
                func.coalesce(func.sum(Finance.amount), 0)
            ).filter(Finance.type == "income").scalar()

            total_expense = self.session.query(
                func.coalesce(func.sum(Finance.amount), 0)
            ).filter(Finance.type == "expense").scalar()

            profit = total_income - total_expense
            total_count = self.session.query(Finance).count()

            # Обновляем карточки
            self.income_card.configure(
                text=f"{total_income:,.0f} ₽".replace(",", " ")
            )
            self.expense_card.configure(
                text=f"{total_expense:,.0f} ₽".replace(",", " ")
            )

            profit_color = COLORS.get("success", "#22C55E") if profit >= 0 else COLORS.get("danger", "#EF4444")
            self.profit_card.configure(
                text=f"{profit:,.0f} ₽".replace(",", " "),
                text_color=profit_color
            )
            self.count_card.configure(text=str(total_count))

            # Загружаем записи
            self._load_records(type_filter)

        except Exception as e:
            print(f"Ошибка загрузки финансов: {e}")

    def _load_records(self, type_filter=None):
        """Загрузка записей."""
        for widget in self.table_list.winfo_children():
            widget.destroy()

        query = self.session.query(Finance)

        if type_filter == "Доходы":
            query = query.filter(Finance.type == "income")
        elif type_filter == "Расходы":
            query = query.filter(Finance.type == "expense")

        records = query.order_by(Finance.created_at.desc()).limit(200).all()

        if not records:
            ctk.CTkLabel(
                self.table_list,
                text="Нет финансовых записей",
                font=FONTS["body"],
                text_color=COLORS["text_muted"]
            ).pack(pady=40)
            return

        # Заголовок таблицы
        header = ctk.CTkFrame(self.table_list, fg_color=COLORS["bg"], corner_radius=0)
        header.pack(fill="x", pady=(0, 5))

        headers = [("Дата", 140), ("Тип", 100), ("Категория", 120), ("Сумма", 130), ("Описание", 300)]
        for title, width in headers:
            ctk.CTkLabel(
                header,
                text=title,
                font=FONTS["small_bold"],
                text_color=COLORS["text_muted"],
                width=width,
                anchor="w"
            ).pack(side="left", padx=10, pady=8)

        # Записи
        for record in records:
            self._create_record_row(record)

    def _create_record_row(self, record: Finance):
        """Создание строки записи."""
        row = ctk.CTkFrame(self.table_list, fg_color=COLORS["card"], corner_radius=6)
        row.pack(fill="x", pady=2)

        # Дата
        date_str = record.created_at.strftime("%d.%m.%Y %H:%M") if record.created_at else "—"
        ctk.CTkLabel(
            row,
            text=date_str,
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
            width=140,
            anchor="w"
        ).pack(side="left", padx=10, pady=10)

        # Тип
        if record.type == "income":
            type_text = "Доход"
            type_color = COLORS.get("success", "#22C55E")
        else:
            type_text = "Расход"
            type_color = COLORS.get("danger", "#EF4444")

        type_frame = ctk.CTkFrame(row, fg_color=type_color, corner_radius=4)
        type_frame.pack(side="left", padx=10)

        ctk.CTkLabel(
            type_frame,
            text=type_text,
            font=FONTS["small_bold"],
            text_color="white"
        ).pack(padx=10, pady=3)

        # Категория
        category_names = {
            "order": "Заказ",
            "refund": "Возврат",
            "purchase": "Закупка",
            "salary": "Зарплата",
            "rent": "Аренда",
        }
        cat_text = category_names.get(record.category, record.category)
        ctk.CTkLabel(
            row,
            text=cat_text,
            font=FONTS["body"],
            width=120,
            anchor="w"
        ).pack(side="left", padx=10)

        # Сумма
        amount_color = COLORS.get("success", "#22C55E") if record.type == "income" else COLORS.get("danger", "#EF4444")
        prefix = "+" if record.type == "income" else "−"
        ctk.CTkLabel(
            row,
            text=f"{prefix}{record.amount:,.0f} ₽".replace(",", " "),
            font=FONTS["body_bold"],
            text_color=amount_color,
            width=130,
            anchor="w"
        ).pack(side="left", padx=10)

        # Описание
        desc = record.description or "—"
        if len(desc) > 50:
            desc = desc[:47] + "..."
        ctk.CTkLabel(
            row,
            text=desc,
            font=FONTS["body"],
            text_color=COLORS["text_muted"],
            width=300,
            anchor="w"
        ).pack(side="left", padx=10)

    def _filter_changed(self, value):
        """Изменение фильтра."""
        self._load_data(type_filter=value)