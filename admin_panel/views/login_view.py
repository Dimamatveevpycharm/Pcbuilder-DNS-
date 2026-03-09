"""
Экран входа в админ-панель.
"""

import customtkinter as ctk
from werkzeug.security import check_password_hash

from admin_panel.config import COLORS, FONTS
from admin_panel.widgets import Toast
from common.database import get_session
from common.models import User


class LoginView(ctk.CTkFrame):
    """Экран авторизации."""

    def __init__(self, parent, app):
        super().__init__(parent, fg_color=COLORS["bg"])

        self.app = app
        self.session = get_session()

        self._create_ui()

    def _create_ui(self):
        """Создание интерфейса."""
        # Центрируем форму
        center_frame = ctk.CTkFrame(self, fg_color="transparent")
        center_frame.place(relx=0.5, rely=0.5, anchor="center")

        # Карточка входа
        card = ctk.CTkFrame(center_frame, fg_color=COLORS["card"], corner_radius=16)
        card.pack(padx=40, pady=40)

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(padx=50, pady=50)

        # Логотип
        ctk.CTkLabel(
            inner,
            text="🖥️",
            font=("Segoe UI", 48)
        ).pack(pady=(0, 10))

        ctk.CTkLabel(
            inner,
            text="PC Builder",
            font=FONTS["heading_large"]
        ).pack()

        ctk.CTkLabel(
            inner,
            text="Панель администратора",
            font=FONTS["body"],
            text_color=COLORS["text_muted"]
        ).pack(pady=(0, 30))

        # Форма
        ctk.CTkLabel(
            inner,
            text="Имя пользователя",
            font=FONTS["small_bold"],
            text_color=COLORS["text_muted"]
        ).pack(anchor="w")

        self.username_entry = ctk.CTkEntry(
            inner,
            width=300,
            height=42,
            font=FONTS["body"],
            corner_radius=8
        )
        self.username_entry.pack(pady=(5, 15))

        ctk.CTkLabel(
            inner,
            text="Пароль",
            font=FONTS["small_bold"],
            text_color=COLORS["text_muted"]
        ).pack(anchor="w")

        self.password_entry = ctk.CTkEntry(
            inner,
            width=300,
            height=42,
            font=FONTS["body"],
            corner_radius=8,
            show="•"
        )
        self.password_entry.pack(pady=(5, 25))

        # Кнопка входа
        self.login_btn = ctk.CTkButton(
            inner,
            text="Войти",
            font=FONTS["body_bold"],
            width=300,
            height=42,
            corner_radius=8,
            command=self._login
        )
        self.login_btn.pack()

        # Сообщение об ошибке
        self.error_label = ctk.CTkLabel(
            inner,
            text="",
            font=FONTS["small"],
            text_color=COLORS["danger"]
        )
        self.error_label.pack(pady=(15, 0))

        # Подсказка
        ctk.CTkLabel(
            inner,
            text="По умолчанию: admin / admin",
            font=FONTS["small"],
            text_color=COLORS["text_muted"]
        ).pack(pady=(20, 0))

        # Bind Enter
        self.username_entry.bind("<Return>", lambda e: self.password_entry.focus())
        self.password_entry.bind("<Return>", lambda e: self._login())

        # Фокус
        self.username_entry.focus()

    def _login(self):
        """Обработка входа."""
        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        if not username or not password:
            self.error_label.configure(text="Заполните все поля")
            return

        # Проверяем пользователя
        user = self.session.query(User).filter(
            (User.username == username) | (User.email == username)
        ).first()

        if not user:
            self.error_label.configure(text="Пользователь не найден")
            return

        if not check_password_hash(user.password_hash, password):
            self.error_label.configure(text="Неверный пароль")
            return

        if user.role != "admin":
            self.error_label.configure(text="Доступ запрещён. Требуются права администратора.")
            return

        # Успешный вход
        self.app.show_main(user)