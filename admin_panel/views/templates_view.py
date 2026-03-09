"""
Управление шаблонами сборок.
"""

import customtkinter as ctk

from admin_panel.config import COLORS, FONTS
from admin_panel.widgets import Toast, ConfirmDialog
from common.database import get_session
from common.models import Build, BuildItem, Component, Category
from common.services.build_service import BuildService


class TemplatesView(ctk.CTkFrame):
    """Управление шаблонами сборок."""

    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")

        self.app = app
        self.session = get_session()
        self.build_service = BuildService(self.session)

        self._create_ui()
        self._load_templates()

    def _create_ui(self):
        """Создание интерфейса."""
        # Заголовок
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(30, 20))

        ctk.CTkLabel(
            header,
            text="Шаблоны сборок",
            font=FONTS["heading_large"]
        ).pack(side="left")

        ctk.CTkButton(
            header,
            text="+ Создать шаблон",
            font=FONTS["body_bold"],
            height=38,
            corner_radius=8,
            command=self._show_create_dialog
        ).pack(side="right")

        # Описание
        ctk.CTkLabel(
            self,
            text="Шаблоны — это готовые конфигурации ПК, которые пользователи могут использовать как основу для своих сборок.",
            font=FONTS["body"],
            text_color=COLORS["text_muted"],
            wraplength=800
        ).pack(anchor="w", padx=30, pady=(0, 20))

        # Список шаблонов
        self.templates_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.templates_frame.pack(fill="both", expand=True, padx=30, pady=(0, 30))

    def _load_templates(self):
        """Загрузка шаблонов."""
        for widget in self.templates_frame.winfo_children():
            widget.destroy()

        templates = self.session.query(Build).filter_by(is_template=True).order_by(Build.build_type).all()

        if not templates:
            empty_frame = ctk.CTkFrame(self.templates_frame, fg_color=COLORS["card"], corner_radius=12)
            empty_frame.pack(fill="x", pady=20)

            ctk.CTkLabel(
                empty_frame,
                text="📋",
                font=("Segoe UI", 48)
            ).pack(pady=(40, 10))

            ctk.CTkLabel(
                empty_frame,
                text="Нет шаблонов",
                font=FONTS["heading"],
                text_color=COLORS["text_muted"]
            ).pack()

            ctk.CTkLabel(
                empty_frame,
                text="Создайте первый шаблон сборки для пользователей",
                font=FONTS["body"],
                text_color=COLORS["text_muted"]
            ).pack(pady=(5, 40))
            return

        # Группируем по типам
        by_type = {}
        for template in templates:
            t = template.build_type
            if t not in by_type:
                by_type[t] = []
            by_type[t].append(template)

        type_names = {
            "office": ("💼", "Офисные"),
            "gaming": ("🎮", "Игровые"),
            "workstation": ("🎨", "Рабочие станции"),
            "custom": ("🖥️", "Другие"),
        }

        for build_type, templates_list in by_type.items():
            icon, name = type_names.get(build_type, ("🖥️", build_type))

            # Заголовок секции
            section_header = ctk.CTkFrame(self.templates_frame, fg_color="transparent")
            section_header.pack(fill="x", pady=(15, 10))

            ctk.CTkLabel(
                section_header,
                text=f"{icon} {name}",
                font=FONTS["subheading"]
            ).pack(side="left")

            # Карточки
            cards_frame = ctk.CTkFrame(self.templates_frame, fg_color="transparent")
            cards_frame.pack(fill="x")

            for i, template in enumerate(templates_list):
                self._create_template_card(cards_frame, template, i)

    def _create_template_card(self, parent, template: Build, index: int):
        """Создание карточки шаблона."""
        card = ctk.CTkFrame(parent, fg_color=COLORS["card"], corner_radius=12)
        card.pack(fill="x", pady=5)

        # Основная информация
        main_frame = ctk.CTkFrame(card, fg_color="transparent")
        main_frame.pack(fill="x", padx=20, pady=15)

        # Левая часть
        info_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        info_frame.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            info_frame,
            text=template.name,
            font=FONTS["body_bold"]
        ).pack(anchor="w")

        if template.description:
            ctk.CTkLabel(
                info_frame,
                text=template.description,
                font=FONTS["small"],
                text_color=COLORS["text_muted"]
            ).pack(anchor="w")

        # Компоненты
        components_text = ", ".join([
            f"{item.component.category.code}" for item in template.items[:5]
        ])
        if len(template.items) > 5:
            components_text += f" +{len(template.items) - 5}"

        ctk.CTkLabel(
            info_frame,
            text=f"Компоненты: {components_text}",
            font=FONTS["small"],
            text_color=COLORS["text_muted"]
        ).pack(anchor="w", pady=(5, 0))

        # Правая часть - цена и кнопки
        right_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        right_frame.pack(side="right")

        ctk.CTkLabel(
            right_frame,
            text=f"{template.total_price:,.0f} ₽".replace(",", " "),
            font=FONTS["heading"],
            text_color=COLORS["primary"]
        ).pack(anchor="e")

        # Статус
        status_frame = ctk.CTkFrame(right_frame, fg_color="transparent")
        status_frame.pack(anchor="e", pady=(5, 0))

        if template.is_complete:
            ctk.CTkLabel(
                status_frame,
                text="✓ Готов",
                font=FONTS["small"],
                text_color=COLORS["success"]
            ).pack(side="left", padx=(0, 10))
        else:
            ctk.CTkLabel(
                status_frame,
                text="⚠ Неполный",
                font=FONTS["small"],
                text_color=COLORS["warning"]
            ).pack(side="left", padx=(0, 10))

        if not template.compatibility_ok:
            ctk.CTkLabel(
                status_frame,
                text="❌ Проблемы",
                font=FONTS["small"],
                text_color=COLORS["danger"]
            ).pack(side="left")

        # Кнопки
        btn_frame = ctk.CTkFrame(card, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=(0, 15))

        ctk.CTkButton(
            btn_frame,
            text="Редактировать",
            font=FONTS["body"],
            fg_color="transparent",
            border_width=1,
            border_color=COLORS["border"],
            text_color=COLORS["text"],
            hover_color=COLORS["bg"],
            height=32,
            command=lambda t=template: self._show_edit_dialog(t)
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_frame,
            text="Удалить",
            font=FONTS["body"],
            fg_color="transparent",
            border_width=1,
            border_color=COLORS["danger"],
            text_color=COLORS["danger"],
            hover_color="#fee2e2",
            height=32,
            command=lambda t=template: self._confirm_delete(t)
        ).pack(side="left")

    def _show_create_dialog(self):
        """Диалог создания шаблона."""
        self._show_template_dialog(None)

    def _show_edit_dialog(self, template: Build):
        """Диалог редактирования шаблона."""
        self._show_template_dialog(template)

    def _show_template_dialog(self, template: Build = None):
        """Диалог создания/редактирования шаблона."""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Создать шаблон" if not template else "Редактировать шаблон")
        dialog.geometry("900x700")
        dialog.transient(self.app)
        dialog.grab_set()

        # Центрирование
        dialog.update_idletasks()
        x = self.app.winfo_rootx() + (self.app.winfo_width() - 900) // 2
        y = self.app.winfo_rooty() + (self.app.winfo_height() - 700) // 2
        dialog.geometry(f"+{x}+{y}")

        # Создаём или клонируем сборку для редактирования
        if template:
            working_build = template
        else:
            working_build = Build(
                name="Новый шаблон",
                is_template=True,
                is_public=True,
                build_type="custom"
            )
            self.session.add(working_build)
            self.session.flush()

        # Левая панель - информация
        left_panel = ctk.CTkFrame(dialog, fg_color=COLORS["card"], width=300)
        left_panel.pack(side="left", fill="y", padx=(0, 1))
        left_panel.pack_propagate(False)

        left_content = ctk.CTkScrollableFrame(left_panel, fg_color="transparent")
        left_content.pack(fill="both", expand=True, padx=20, pady=20)

        # Название
        ctk.CTkLabel(left_content, text="Название *", font=FONTS["small_bold"]).pack(anchor="w", pady=(0, 5))
        name_entry = ctk.CTkEntry(left_content, width=260, height=38)
        name_entry.pack(pady=(0, 15))
        name_entry.insert(0, working_build.name)

        # Тип
        ctk.CTkLabel(left_content, text="Тип сборки", font=FONTS["small_bold"]).pack(anchor="w", pady=(0, 5))
        type_var = ctk.StringVar(value=working_build.build_type)
        ctk.CTkOptionMenu(
            left_content,
            values=["office", "gaming", "workstation", "custom"],
            variable=type_var,
            width=260
        ).pack(pady=(0, 15))

        # Описание
        ctk.CTkLabel(left_content, text="Описание", font=FONTS["small_bold"]).pack(anchor="w", pady=(0, 5))
        desc_entry = ctk.CTkTextbox(left_content, width=260, height=80)
        desc_entry.pack(pady=(0, 15))
        if working_build.description:
            desc_entry.insert("1.0", working_build.description)

        # Итого
        total_frame = ctk.CTkFrame(left_content, fg_color=COLORS["bg"], corner_radius=8)
        total_frame.pack(fill="x", pady=(20, 0))

        ctk.CTkLabel(
            total_frame,
            text="Итого:",
            font=FONTS["body"]
        ).pack(anchor="w", padx=15, pady=(10, 0))

        total_label = ctk.CTkLabel(
            total_frame,
            text=f"{working_build.total_price:,.0f} ₽".replace(",", " "),
            font=FONTS["heading"],
            text_color=COLORS["primary"]
        )
        total_label.pack(anchor="w", padx=15, pady=(0, 10))

        # Правая панель - компоненты
        right_panel = ctk.CTkFrame(dialog, fg_color="transparent")
        right_panel.pack(side="left", fill="both", expand=True)

        ctk.CTkLabel(
            right_panel,
            text="Компоненты",
            font=FONTS["subheading"]
        ).pack(anchor="w", padx=20, pady=(20, 10))

        components_frame = ctk.CTkScrollableFrame(right_panel, fg_color="transparent")
        components_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        # Загружаем категории и компоненты
        categories = self.session.query(Category).order_by(Category.sort_order).all()
        selected_components = {}  # category_id -> component_id

        # Заполняем текущие компоненты
        for item in working_build.items:
            selected_components[item.component.category_id] = item.component_id

        category_vars = {}

        def update_total():
            total = 0
            for cat_id, var in category_vars.items():
                comp_id = var.get()
                if comp_id and comp_id != "0":
                    comp = self.session.query(Component).get(int(comp_id))
                    if comp:
                        total += comp.price
            total_label.configure(text=f"{total:,.0f} ₽".replace(",", " "))

        for category in categories:
            cat_frame = ctk.CTkFrame(components_frame, fg_color=COLORS["card"], corner_radius=8)
            cat_frame.pack(fill="x", pady=5)

            ctk.CTkLabel(
                cat_frame,
                text=category.name,
                font=FONTS["body_bold"]
            ).pack(anchor="w", padx=15, pady=(10, 5))

            # Получаем компоненты категории
            components = self.session.query(Component).filter_by(
                category_id=category.id,
                is_active=True
            ).order_by(Component.price).all()

            values = ["— Не выбрано —"] + [
                f"{c.name} — {c.price:,.0f} ₽".replace(",", " ") for c in components
            ]
            value_map = {values[0]: "0"}
            for i, c in enumerate(components):
                value_map[values[i + 1]] = str(c.id)

            # Текущее значение
            current_value = values[0]
            if category.id in selected_components:
                comp_id = selected_components[category.id]
                for i, c in enumerate(components):
                    if c.id == comp_id:
                        current_value = values[i + 1]
                        break

            var = ctk.StringVar(value=current_value)
            category_vars[category.id] = ctk.StringVar(value=value_map.get(current_value, "0"))

            def on_select(value, cat_id=category.id, vmap=value_map):
                category_vars[cat_id].set(vmap.get(value, "0"))
                update_total()

            menu = ctk.CTkOptionMenu(
                cat_frame,
                values=values,
                variable=var,
                width=520,
                command=on_select
            )
            menu.pack(padx=15, pady=(0, 10))

        # Кнопки
        btn_frame = ctk.CTkFrame(right_panel, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=15)

        def cancel():
            if not template:
                # Удаляем созданную, но не сохранённую сборку
                self.session.rollback()
            dialog.destroy()

        def save():
            try:
                working_build.name = name_entry.get().strip()
                if not working_build.name:
                    Toast(self.app, "Введите название", "warning")
                    return

                working_build.build_type = type_var.get()
                working_build.description = desc_entry.get("1.0", "end").strip() or None
                working_build.is_template = True
                working_build.is_public = True

                # Удаляем старые компоненты
                for item in working_build.items[:]:
                    self.session.delete(item)

                # Добавляем новые
                for cat_id, var in category_vars.items():
                    comp_id = var.get()
                    if comp_id and comp_id != "0":
                        item = BuildItem(
                            build_id=working_build.id,
                            component_id=int(comp_id),
                            quantity=1
                        )
                        self.session.add(item)

                self.session.commit()

                # Обновляем статистику
                self.build_service._update_build_stats(working_build)

                dialog.destroy()
                self._load_templates()
                Toast(self.app, "Шаблон сохранён", "success")

            except Exception as e:
                self.session.rollback()
                Toast(self.app, f"Ошибка: {e}", "error")

        ctk.CTkButton(
            btn_frame,
            text="Отмена",
            font=FONTS["body"],
            fg_color="transparent",
            border_width=1,
            border_color=COLORS["border"],
            text_color=COLORS["text"],
            hover_color=COLORS["bg"],
            command=cancel
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_frame,
            text="Сохранить шаблон",
            font=FONTS["body_bold"],
            command=save
        ).pack(side="left")

    def _confirm_delete(self, template: Build):
        """Подтверждение удаления."""

        def delete():
            try:
                self.session.delete(template)
                self.session.commit()
                self._load_templates()
                Toast(self.app, "Шаблон удалён", "success")
            except Exception as e:
                Toast(self.app, f"Ошибка: {e}", "error")

        ConfirmDialog(
            self.app,
            "Удаление шаблона",
            f"Вы уверены, что хотите удалить шаблон \"{template.name}\"?",
            on_confirm=delete,
            confirm_text="Удалить",
            danger=True
        )