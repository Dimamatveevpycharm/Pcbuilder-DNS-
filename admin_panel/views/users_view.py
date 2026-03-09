"""
Управление пользователями.
"""

import customtkinter as ctk
from datetime import datetime
from werkzeug.security import generate_password_hash

from admin_panel.config import COLORS, FONTS
from admin_panel.widgets import Toast, ConfirmDialog, SearchEntry
from common.database import get_session
from common.models import User


class UsersView(ctk.CTkFrame):
    """Управление пользователями."""

    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")

        self.app = app
        self.session = get_session()

        self._create_ui()
        self._load_users()

    def _create_ui(self):
        """Создание интерфейса."""
        # Заголовок
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(30, 20))

        ctk.CTkLabel(
            header,
            text="Управление пользователями",
            font=FONTS["heading_large"]
        ).pack(side="left")

        ctk.CTkButton(
            header,
            text="+ Добавить пользователя",
            font=FONTS["body_bold"],
            height=38,
            corner_radius=8,
            command=self._show_add_dialog
        ).pack(side="right")

        # Фильтры
        filters = ctk.CTkFrame(self, fg_color="transparent")
        filters.pack(fill="x", padx=30, pady=(0, 15))

        # Фильтр по роли
        ctk.CTkLabel(filters, text="Роль:", font=FONTS["body"]).pack(side="left")

        self.role_filter = ctk.CTkOptionMenu(
            filters,
            values=["Все", "Администраторы", "Пользователи"],
            command=self._filter_by_role,
            width=150
        )
        self.role_filter.pack(side="left", padx=(10, 20))

        # Поиск
        self.search = SearchEntry(
            filters,
            placeholder="Поиск по имени или email...",
            on_search=self._search_users
        )
        self.search.pack(side="left", fill="x", expand=True)

        # Таблица
        self.users_frame = ctk.CTkFrame(self, fg_color=COLORS["card"], corner_radius=12)
        self.users_frame.pack(fill="both", expand=True, padx=30, pady=(0, 30))

        self.users_list = ctk.CTkScrollableFrame(self.users_frame, fg_color="transparent")
        self.users_list.pack(fill="both", expand=True, padx=15, pady=15)

    def _load_users(self, role: str = None, search: str = None):
        """Загрузка пользователей."""
        for widget in self.users_list.winfo_children():
            widget.destroy()

        query = self.session.query(User)

        if role == "Администраторы":
            query = query.filter_by(role="admin")
        elif role == "Пользователи":
            query = query.filter_by(role="user")

        if search:
            query = query.filter(
                (User.username.ilike(f"%{search}%")) |
                (User.email.ilike(f"%{search}%"))
            )

        users = query.order_by(User.created_at.desc()).all()

        if not users:
            ctk.CTkLabel(
                self.users_list,
                text="Нет пользователей",
                font=FONTS["body"],
                text_color=COLORS["text_muted"]
            ).pack(pady=40)
            return

        # Заголовок таблицы
        header = ctk.CTkFrame(self.users_list, fg_color=COLORS["bg"], corner_radius=0)
        header.pack(fill="x", pady=(0, 5))

        headers = [
            ("Пользователь", 200), ("Email", 200), ("Роль", 100),
            ("Статус", 100), ("Регистрация", 120), ("", 100)
        ]
        for title, width in headers:
            ctk.CTkLabel(
                header,
                text=title,
                font=FONTS["small_bold"],
                text_color=COLORS["text_muted"],
                width=width,
                anchor="w"
            ).pack(side="left", padx=10, pady=8)

        for user in users:
            self._create_user_row(user)

    def _create_user_row(self, user: User):
        """Создание строки пользователя."""
        row = ctk.CTkFrame(self.users_list, fg_color=COLORS["card"], corner_radius=6)
        row.pack(fill="x", pady=2)

        # Имя пользователя
        user_frame = ctk.CTkFrame(row, fg_color="transparent", width=200)
        user_frame.pack(side="left", padx=10, pady=10)
        user_frame.pack_propagate(False)

        ctk.CTkLabel(
            user_frame,
            text=user.username,
            font=FONTS["body_bold"],
            anchor="w"
        ).pack(anchor="w")

        if user.first_name or user.last_name:
            ctk.CTkLabel(
                user_frame,
                text=f"{user.first_name or ''} {user.last_name or ''}".strip(),
                font=FONTS["small"],
                text_color=COLORS["text_muted"],
                anchor="w"
            ).pack(anchor="w")

        # Email
        ctk.CTkLabel(
            row,
            text=user.email,
            font=FONTS["body"],
            width=200,
            anchor="w"
        ).pack(side="left", padx=10)

        # Роль
        role_text = "Админ" if user.role == "admin" else "Пользователь"
        role_color = COLORS["primary"] if user.role == "admin" else COLORS["secondary"]

        role_frame = ctk.CTkFrame(row, fg_color=role_color, corner_radius=4)
        role_frame.pack(side="left", padx=10)

        ctk.CTkLabel(
            role_frame,
            text=role_text,
            font=FONTS["small_bold"],
            text_color="white"
        ).pack(padx=8, pady=2)

        # Статус
        status_text = "Активен" if user.is_active else "Заблокирован"
        status_color = COLORS["success"] if user.is_active else COLORS["danger"]

        ctk.CTkLabel(
            row,
            text=status_text,
            font=FONTS["body"],
            text_color=status_color,
            width=100,
            anchor="w"
        ).pack(side="left", padx=10)

        # Дата регистрации
        ctk.CTkLabel(
            row,
            text=user.created_at.strftime("%d.%m.%Y") if user.created_at else "-",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
            width=120,
            anchor="w"
        ).pack(side="left", padx=10)

        # Кнопки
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
            command=lambda u=user: self._show_edit_dialog(u)
        ).pack(side="left", padx=2)

        # Не даём удалить самого себя
        if user.id != self.app.current_user.id:
            ctk.CTkButton(
                actions,
                text="🗑️",
                font=FONTS["body"],
                width=32,
                height=32,
                fg_color="transparent",
                hover_color=COLORS["bg"],
                command=lambda u=user: self._confirm_delete(u)
            ).pack(side="left", padx=2)

    def _filter_by_role(self, role: str):
        """Фильтрация по роли."""
        self._load_users(role=role, search=self.search.get())

    def _search_users(self, query: str):
        """Поиск пользователей."""
        self._load_users(role=self.role_filter.get(), search=query)

    def _show_add_dialog(self):
        """Диалог добавления пользователя."""
        self._show_user_dialog(None)

    def _show_edit_dialog(self, user: User):
        """Диалог редактирования пользователя."""
        self._show_user_dialog(user)

    def _show_user_dialog(self, user: User = None):
        """Диалог добавления/редактирования пользователя."""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Добавить пользователя" if not user else "Редактировать пользователя")
        dialog.geometry("450x600")
        dialog.transient(self.app)
        dialog.grab_set()

        # Центрирование
        dialog.update_idletasks()
        x = self.app.winfo_rootx() + (self.app.winfo_width() - 450) // 2
        y = self.app.winfo_rooty() + (self.app.winfo_height() - 600) // 2
        dialog.geometry(f"+{x}+{y}")

        # Форма
        form = ctk.CTkScrollableFrame(dialog, fg_color="transparent")
        form.pack(fill="both", expand=True, padx=30, pady=20)

        # Username
        ctk.CTkLabel(form, text="Имя пользователя *", font=FONTS["small_bold"]).pack(anchor="w", pady=(0, 5))
        username_entry = ctk.CTkEntry(form, width=390, height=38)
        username_entry.pack(pady=(0, 15))
        if user:
            username_entry.insert(0, user.username)

        # Email
        ctk.CTkLabel(form, text="Email *", font=FONTS["small_bold"]).pack(anchor="w", pady=(0, 5))
        email_entry = ctk.CTkEntry(form, width=390, height=38)
        email_entry.pack(pady=(0, 15))
        if user:
            email_entry.insert(0, user.email)

        # Пароль
        password_label = "Новый пароль" if user else "Пароль *"
        ctk.CTkLabel(form, text=password_label, font=FONTS["small_bold"]).pack(anchor="w", pady=(0, 5))
        password_entry = ctk.CTkEntry(form, width=390, height=38, show="•")
        password_entry.pack(pady=(0, 15))

        if user:
            ctk.CTkLabel(
                form,
                text="Оставьте пустым, чтобы не менять",
                font=FONTS["small"],
                text_color=COLORS["text_muted"]
            ).pack(anchor="w", pady=(0, 15))

        # Имя
        ctk.CTkLabel(form, text="Имя", font=FONTS["small_bold"]).pack(anchor="w", pady=(0, 5))
        first_name_entry = ctk.CTkEntry(form, width=390, height=38)
        first_name_entry.pack(pady=(0, 15))
        if user and user.first_name:
            first_name_entry.insert(0, user.first_name)

        # Фамилия
        ctk.CTkLabel(form, text="Фамилия", font=FONTS["small_bold"]).pack(anchor="w", pady=(0, 5))
        last_name_entry = ctk.CTkEntry(form, width=390, height=38)
        last_name_entry.pack(pady=(0, 15))
        if user and user.last_name:
            last_name_entry.insert(0, user.last_name)

        # Телефон
        ctk.CTkLabel(form, text="Телефон", font=FONTS["small_bold"]).pack(anchor="w", pady=(0, 5))
        phone_entry = ctk.CTkEntry(form, width=390, height=38)
        phone_entry.pack(pady=(0, 15))
        if user and user.phone:
            phone_entry.insert(0, user.phone)

        # Роль
        ctk.CTkLabel(form, text="Роль", font=FONTS["small_bold"]).pack(anchor="w", pady=(0, 5))
        role_var = ctk.StringVar(value="Администратор" if (user and user.role == "admin") else "Пользователь")
        ctk.CTkOptionMenu(
            form,
            values=["Пользователь", "Администратор"],
            variable=role_var,
            width=390
        ).pack(pady=(0, 15))

        # Активен
        active_var = ctk.BooleanVar(value=user.is_active if user else True)
        ctk.CTkCheckBox(
            form,
            text="Активен (может входить в систему)",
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
                username = username_entry.get().strip()
                email = email_entry.get().strip()
                password = password_entry.get()

                if not username or not email:
                    error_label.configure(text="Заполните обязательные поля")
                    return

                if not user and not password:
                    error_label.configure(text="Укажите пароль")
                    return

                if len(password) > 0 and len(password) < 6:
                    error_label.configure(text="Пароль должен быть не менее 6 символов")
                    return

                # Проверка уникальности
                existing = self.session.query(User).filter(
                    (User.username == username) | (User.email == email)
                ).first()

                if existing and (not user or existing.id != user.id):
                    error_label.configure(text="Пользователь с таким именем или email уже существует")
                    return

                role = "admin" if role_var.get() == "Администратор" else "user"

                if user:
                    user.username = username
                    user.email = email
                    user.first_name = first_name_entry.get().strip() or None
                    user.last_name = last_name_entry.get().strip() or None
                    user.phone = phone_entry.get().strip() or None
                    user.role = role
                    user.is_active = active_var.get()

                    if password:
                        user.password_hash = generate_password_hash(password)
                else:
                    new_user = User(
                        username=username,
                        email=email,
                        password_hash=generate_password_hash(password),
                        first_name=first_name_entry.get().strip() or None,
                        last_name=last_name_entry.get().strip() or None,
                        phone=phone_entry.get().strip() or None,
                        role=role,
                        is_active=active_var.get()
                    )
                    self.session.add(new_user)

                self.session.commit()
                dialog.destroy()
                self._load_users()
                Toast(self.app, "Пользователь сохранён", "success")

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

    def _confirm_delete(self, user: User):
        """Подтверждение удаления."""

        def delete():
            try:
                self.session.delete(user)
                self.session.commit()
                self._load_users()
                Toast(self.app, "Пользователь удалён", "success")
            except Exception as e:
                Toast(self.app, f"Ошибка: {e}", "error")

        ConfirmDialog(
            self.app,
            "Удаление пользователя",
            f"Вы уверены, что хотите удалить пользователя \"{user.username}\"?\n\nВсе его заказы и сборки также будут удалены!",
            on_confirm=delete,
            confirm_text="Удалить",
            danger=True
        )