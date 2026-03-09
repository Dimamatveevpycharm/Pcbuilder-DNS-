"""
Управление компонентами.
"""

import customtkinter as ctk
import json
from typing import Optional

from admin_panel.config import COLORS, FONTS, COMPONENT_CATEGORIES
from admin_panel.widgets import Toast, ConfirmDialog, SearchEntry
from common.database import get_session
from common.models import Component, Category


class ComponentsView(ctk.CTkFrame):
    """Управление компонентами."""

    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")

        self.app = app
        self.session = get_session()
        self.selected_category = None
        self.selected_component = None

        self._create_ui()
        self._load_categories()

    def _create_ui(self):
        """Создание интерфейса."""
        # Заголовок
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(30, 20))

        ctk.CTkLabel(
            header,
            text="Управление компонентами",
            font=FONTS["heading_large"]
        ).pack(side="left")

        ctk.CTkButton(
            header,
            text="+ Добавить компонент",
            font=FONTS["body_bold"],
            height=38,
            corner_radius=8,
            command=self._show_add_dialog
        ).pack(side="right")

        # Основной контент
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=30, pady=(0, 30))

        content.grid_columnconfigure(0, weight=0, minsize=200)
        content.grid_columnconfigure(1, weight=1)
        content.grid_rowconfigure(0, weight=1)

        # Категории слева
        categories_frame = ctk.CTkFrame(content, fg_color=COLORS["card"], corner_radius=12)
        categories_frame.grid(row=0, column=0, padx=(0, 15), sticky="nsew")

        ctk.CTkLabel(
            categories_frame,
            text="Категории",
            font=FONTS["subheading"]
        ).pack(anchor="w", padx=15, pady=(15, 10))

        self.categories_list = ctk.CTkScrollableFrame(
            categories_frame,
            fg_color="transparent"
        )
        self.categories_list.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Компоненты справа
        components_frame = ctk.CTkFrame(content, fg_color=COLORS["card"], corner_radius=12)
        components_frame.grid(row=0, column=1, sticky="nsew")

        # Поиск
        search_frame = ctk.CTkFrame(components_frame, fg_color="transparent")
        search_frame.pack(fill="x", padx=15, pady=15)

        self.search_entry = SearchEntry(
            search_frame,
            placeholder="Поиск компонентов...",
            on_search=self._search_components
        )
        self.search_entry.pack(side="left", fill="x", expand=True)

        # Таблица компонентов
        self.components_list = ctk.CTkScrollableFrame(
            components_frame,
            fg_color="transparent"
        )
        self.components_list.pack(fill="both", expand=True, padx=15, pady=(0, 15))

    def _load_categories(self):
        """Загрузка категорий."""
        for widget in self.categories_list.winfo_children():
            widget.destroy()

        categories = self.session.query(Category).order_by(Category.sort_order).all()

        # Кнопка "Все"
        all_btn = ctk.CTkButton(
            self.categories_list,
            text="Все компоненты",
            font=FONTS["body"],
            fg_color=COLORS["primary"] if not self.selected_category else "transparent",
            text_color="white" if not self.selected_category else COLORS["text"],
            hover_color=COLORS["bg"],
            anchor="w",
            height=36,
            corner_radius=6,
            command=lambda: self._select_category(None)
        )
        all_btn.pack(fill="x", pady=2)

        for cat in categories:
            count = self.session.query(Component).filter_by(category_id=cat.id).count()

            btn = ctk.CTkButton(
                self.categories_list,
                text=f"{cat.name} ({count})",
                font=FONTS["body"],
                fg_color=COLORS["primary"] if self.selected_category == cat.id else "transparent",
                text_color="white" if self.selected_category == cat.id else COLORS["text"],
                hover_color=COLORS["bg"],
                anchor="w",
                height=36,
                corner_radius=6,
                command=lambda c=cat: self._select_category(c.id)
            )
            btn.pack(fill="x", pady=2)

    def _select_category(self, category_id: Optional[int]):
        """Выбор категории."""
        self.selected_category = category_id
        self._load_categories()
        self._load_components()

    def _load_components(self, search: str = None):
        """Загрузка компонентов."""
        for widget in self.components_list.winfo_children():
            widget.destroy()

        query = self.session.query(Component)

        if self.selected_category:
            query = query.filter_by(category_id=self.selected_category)

        if search:
            query = query.filter(Component.name.ilike(f"%{search}%"))

        components = query.order_by(Component.name).all()

        if not components:
            ctk.CTkLabel(
                self.components_list,
                text="Нет компонентов",
                font=FONTS["body"],
                text_color=COLORS["text_muted"]
            ).pack(pady=40)
            return

        # Заголовок таблицы
        header = ctk.CTkFrame(self.components_list, fg_color=COLORS["bg"], corner_radius=0)
        header.pack(fill="x", pady=(0, 5))

        headers = [("Название", 250), ("Категория", 120), ("Цена", 100), ("Склад", 80), ("", 100)]
        for title, width in headers:
            ctk.CTkLabel(
                header,
                text=title,
                font=FONTS["small_bold"],
                text_color=COLORS["text_muted"],
                width=width,
                anchor="w"
            ).pack(side="left", padx=10, pady=8)

        # Строки
        for comp in components:
            self._create_component_row(comp)

    def _create_component_row(self, component: Component):
        """Создание строки компонента."""
        row = ctk.CTkFrame(self.components_list, fg_color=COLORS["card"], corner_radius=6)
        row.pack(fill="x", pady=2)

        # Название
        ctk.CTkLabel(
            row,
            text=component.name[:35] + ("..." if len(component.name) > 35 else ""),
            font=FONTS["body"],
            width=250,
            anchor="w"
        ).pack(side="left", padx=10, pady=10)

        # Категория
        ctk.CTkLabel(
            row,
            text=component.category.name if component.category else "-",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
            width=120,
            anchor="w"
        ).pack(side="left", padx=10)

        # Цена
        ctk.CTkLabel(
            row,
            text=f"{component.price:,.0f} ₽".replace(",", " "),
            font=FONTS["body_bold"],
            width=100,
            anchor="w"
        ).pack(side="left", padx=10)

        # Склад
        stock_color = COLORS["success"] if component.stock > 5 else (
            COLORS["warning"] if component.stock > 0 else COLORS["danger"]
        )
        ctk.CTkLabel(
            row,
            text=f"{component.stock} шт.",
            font=FONTS["body"],
            text_color=stock_color,
            width=80,
            anchor="w"
        ).pack(side="left", padx=10)

        # Кнопки действий
        actions = ctk.CTkFrame(row, fg_color="transparent")
        actions.pack(side="right", padx=10)

        ctk.CTkButton(
            actions,
            text="✏️",
            font=FONTS["body"],
            width=32,
            height=32,
            fg_color="transparent",
            hover_color=COLORS["bg"],
            command=lambda c=component: self._show_edit_dialog(c)
        ).pack(side="left", padx=2)

        ctk.CTkButton(
            actions,
            text="🗑️",
            font=FONTS["body"],
            width=32,
            height=32,
            fg_color="transparent",
            hover_color=COLORS["bg"],
            command=lambda c=component: self._confirm_delete(c)
        ).pack(side="left", padx=2)

    def _search_components(self, query: str):
        """Поиск компонентов."""
        self._load_components(query if query else None)

    def _show_add_dialog(self):
        """Диалог добавления компонента."""
        self._show_component_dialog(None)

    def _show_edit_dialog(self, component: Component):
        """Диалог редактирования компонента."""
        self._show_component_dialog(component)

    def _show_component_dialog(self, component: Optional[Component]):
        """Диалог добавления/редактирования компонента."""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Добавить компонент" if not component else "Редактировать компонент")
        dialog.geometry("500x650")
        dialog.transient(self.app)
        dialog.grab_set()

        # Центрирование
        dialog.update_idletasks()
        x = self.app.winfo_rootx() + (self.app.winfo_width() - 500) // 2
        y = self.app.winfo_rooty() + (self.app.winfo_height() - 650) // 2
        dialog.geometry(f"+{x}+{y}")

        # Форма
        form = ctk.CTkScrollableFrame(dialog, fg_color="transparent")
        form.pack(fill="both", expand=True, padx=30, pady=20)

        # Категория
        ctk.CTkLabel(form, text="Категория *", font=FONTS["small_bold"]).pack(anchor="w", pady=(0, 5))
        categories = self.session.query(Category).order_by(Category.sort_order).all()
        cat_names = [c.name for c in categories]
        cat_map = {c.name: c.id for c in categories}

        category_var = ctk.StringVar(value=component.category.name if component and component.category else "")
        category_menu = ctk.CTkOptionMenu(
            form,
            values=cat_names,
            variable=category_var,
            width=440,
            height=38
        )
        category_menu.pack(pady=(0, 15))

        # Название
        ctk.CTkLabel(form, text="Название *", font=FONTS["small_bold"]).pack(anchor="w", pady=(0, 5))
        name_entry = ctk.CTkEntry(form, width=440, height=38)
        name_entry.pack(pady=(0, 15))
        if component:
            name_entry.insert(0, component.name)

        # Бренд
        ctk.CTkLabel(form, text="Бренд", font=FONTS["small_bold"]).pack(anchor="w", pady=(0, 5))
        brand_entry = ctk.CTkEntry(form, width=440, height=38)
        brand_entry.pack(pady=(0, 15))
        if component and component.brand:
            brand_entry.insert(0, component.brand)

        # Цена
        ctk.CTkLabel(form, text="Цена (₽) *", font=FONTS["small_bold"]).pack(anchor="w", pady=(0, 5))
        price_entry = ctk.CTkEntry(form, width=440, height=38)
        price_entry.pack(pady=(0, 15))
        if component:
            price_entry.insert(0, str(int(component.price)))

        # Количество на складе
        ctk.CTkLabel(form, text="Количество на складе *", font=FONTS["small_bold"]).pack(anchor="w", pady=(0, 5))
        stock_entry = ctk.CTkEntry(form, width=440, height=38)
        stock_entry.pack(pady=(0, 15))
        if component:
            stock_entry.insert(0, str(component.stock))
        else:
            stock_entry.insert(0, "0")

        # Описание
        ctk.CTkLabel(form, text="Описание", font=FONTS["small_bold"]).pack(anchor="w", pady=(0, 5))
        desc_entry = ctk.CTkTextbox(form, width=440, height=80)
        desc_entry.pack(pady=(0, 15))
        if component and component.description:
            desc_entry.insert("1.0", component.description)

        # Характеристики (JSON)
        ctk.CTkLabel(form, text="Характеристики (JSON)", font=FONTS["small_bold"]).pack(anchor="w", pady=(0, 5))
        specs_entry = ctk.CTkTextbox(form, width=440, height=100)
        specs_entry.pack(pady=(0, 15))
        if component and component.specs:
            specs_entry.insert("1.0", json.dumps(component.specs, ensure_ascii=False, indent=2))
        else:
            specs_entry.insert("1.0", "{}")

        # Активен
        active_var = ctk.BooleanVar(value=component.is_active if component else True)
        ctk.CTkCheckBox(
            form,
            text="Активен (отображается на сайте)",
            variable=active_var
        ).pack(anchor="w", pady=(0, 15))

        # Ошибка
        error_label = ctk.CTkLabel(form, text="", font=FONTS["small"], text_color=COLORS["danger"])
        error_label.pack(pady=(0, 10))

        # Кнопки
        btn_frame = ctk.CTkFrame(form, fg_color="transparent")
        btn_frame.pack(fill="x", pady=(10, 0))

        def save():
            try:
                # Валидация
                cat_name = category_var.get()
                name = name_entry.get().strip()
                price_str = price_entry.get().strip()
                stock_str = stock_entry.get().strip()

                if not cat_name or not name or not price_str or not stock_str:
                    error_label.configure(text="Заполните обязательные поля")
                    return

                try:
                    price = float(price_str)
                    stock = int(stock_str)
                except ValueError:
                    error_label.configure(text="Некорректные значения цены или количества")
                    return

                # Парсинг specs
                specs_text = specs_entry.get("1.0", "end").strip()
                try:
                    specs = json.loads(specs_text) if specs_text else {}
                except json.JSONDecodeError:
                    error_label.configure(text="Некорректный JSON в характеристиках")
                    return

                if component:
                    # Редактирование
                    component.category_id = cat_map[cat_name]
                    component.name = name
                    component.brand = brand_entry.get().strip() or None
                    component.price = price
                    component.stock = stock
                    component.description = desc_entry.get("1.0", "end").strip() or None
                    component.specs = specs
                    component.is_active = active_var.get()
                else:
                    # Создание
                    new_comp = Component(
                        category_id=cat_map[cat_name],
                        name=name,
                        brand=brand_entry.get().strip() or None,
                        price=price,
                        stock=stock,
                        description=desc_entry.get("1.0", "end").strip() or None,
                        specs=specs,
                        is_active=active_var.get()
                    )
                    self.session.add(new_comp)

                self.session.commit()
                dialog.destroy()
                self._load_categories()
                self._load_components()
                Toast(self.app, "Компонент сохранён", "success")

            except Exception as e:
                error_label.configure(text=f"Ошибка: {e}")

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

    def _confirm_delete(self, component: Component):
        """Подтверждение удаления."""

        def delete():
            try:
                self.session.delete(component)
                self.session.commit()
                self._load_categories()
                self._load_components()
                Toast(self.app, "Компонент удалён", "success")
            except Exception as e:
                Toast(self.app, f"Ошибка: {e}", "error")

        ConfirmDialog(
            self.app,
            "Удаление компонента",
            f"Вы уверены, что хотите удалить компонент \"{component.name}\"?",
            on_confirm=delete,
            confirm_text="Удалить",
            danger=True
        )