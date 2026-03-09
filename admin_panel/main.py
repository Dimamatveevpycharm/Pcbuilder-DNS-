"""
Главный модуль админ-панели.
Точка входа для desktop-приложения.
"""

import sys
from pathlib import Path

# Добавляем корень проекта в path
sys.path.insert(0, str(Path(__file__).parent.parent))

import customtkinter as ctk
from admin_panel.config import (
    setup_appearance, WINDOW_WIDTH, WINDOW_HEIGHT,
    MIN_WIDTH, MIN_HEIGHT, COLORS, FONTS
)
from admin_panel.views.login_view import LoginView
from admin_panel.views.dashboard_view import DashboardView
from admin_panel.views.components_view import ComponentsView
from admin_panel.views.orders_view import OrdersView
from admin_panel.views.users_view import UsersView
from admin_panel.views.templates_view import TemplatesView
from admin_panel.views.finance_view import FinanceView  # ← ДОБАВЛЕНО

from common.database import init_db, get_session


class AdminApp(ctk.CTk):
    """Главное окно админ-панели."""

    def __init__(self):
        super().__init__()

        # Настройка окна
        self.title("PC Builder - Панель администратора")
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.minsize(MIN_WIDTH, MIN_HEIGHT)

        # Инициализация БД
        init_db()
        self.session = get_session()

        # Текущий пользователь
        self.current_user = None

        # Контейнер для контента
        self.container = ctk.CTkFrame(self, fg_color=COLORS["bg"])
        self.container.pack(fill="both", expand=True)

        # Показываем экран входа
        self.show_login()

    def show_login(self):
        """Показать экран входа."""
        self._clear_container()
        LoginView(self.container, self).pack(fill="both", expand=True)

    def show_main(self, user):
        """Показать главный интерфейс."""
        self.current_user = user
        self._clear_container()

        # Боковая панель
        self.sidebar = self._create_sidebar()
        self.sidebar.pack(side="left", fill="y")

        # Основной контент
        self.content_frame = ctk.CTkFrame(self.container, fg_color=COLORS["bg"])
        self.content_frame.pack(side="left", fill="both", expand=True)

        # Показываем дашборд по умолчанию
        self.show_view("dashboard")

    def _create_sidebar(self) -> ctk.CTkFrame:
        """Создать боковую панель."""
        sidebar = ctk.CTkFrame(
            self.container,
            width=240,
            fg_color=COLORS["card"],
            corner_radius=0
        )

        # Логотип
        logo_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        logo_frame.pack(fill="x", padx=20, pady=20)

        ctk.CTkLabel(
            logo_frame,
            text="🖥️ PC Builder",
            font=FONTS["heading"],
            text_color=COLORS["primary"]
        ).pack(anchor="w")

        ctk.CTkLabel(
            logo_frame,
            text="Панель управления",
            font=FONTS["small"],
            text_color=COLORS["text_muted"]
        ).pack(anchor="w")

        # Меню
        menu_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        menu_frame.pack(fill="x", padx=10, pady=10)

        menu_items = [
            ("📊", "Дашборд", "dashboard"),
            ("🔧", "Компоненты", "components"),
            ("📦", "Заказы", "orders"),
            ("👥", "Пользователи", "users"),
            ("📋", "Шаблоны сборок", "templates"),
            ("💰", "Финансы", "finance"),  # ← ДОБАВЛЕНО
        ]

        self.menu_buttons = {}

        for icon, title, view_name in menu_items:
            btn = ctk.CTkButton(
                menu_frame,
                text=f"  {icon}  {title}",
                font=FONTS["body"],
                fg_color="transparent",
                text_color=COLORS["text"],
                hover_color=COLORS["bg"],
                anchor="w",
                height=40,
                corner_radius=8,
                command=lambda v=view_name: self.show_view(v)
            )
            btn.pack(fill="x", pady=2)
            self.menu_buttons[view_name] = btn

        # Пользователь
        user_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        user_frame.pack(side="bottom", fill="x", padx=20, pady=20)

        ctk.CTkLabel(
            user_frame,
            text=f"👤 {self.current_user.username}",
            font=FONTS["body_bold"]
        ).pack(anchor="w")

        ctk.CTkLabel(
            user_frame,
            text=self.current_user.email,
            font=FONTS["small"],
            text_color=COLORS["text_muted"]
        ).pack(anchor="w")

        ctk.CTkButton(
            user_frame,
            text="Выйти",
            font=FONTS["small"],
            fg_color="transparent",
            text_color=COLORS["danger"],
            hover_color=COLORS["bg"],
            anchor="w",
            height=30,
            command=self._logout
        ).pack(anchor="w", pady=(10, 0))

        return sidebar

    def show_view(self, view_name: str):
        """Показать определённый экран."""
        # Очищаем контент
        for widget in self.content_frame.winfo_children():
            widget.destroy()

        # Обновляем меню
        for name, btn in self.menu_buttons.items():
            if name == view_name:
                btn.configure(fg_color=COLORS["primary"], text_color="white")
            else:
                btn.configure(fg_color="transparent", text_color=COLORS["text"])

        # Создаём нужный view
        views = {
            "dashboard": DashboardView,
            "components": ComponentsView,
            "orders": OrdersView,
            "users": UsersView,
            "templates": TemplatesView,
            "finance": FinanceView,  # ← ДОБАВЛЕНО
        }

        view_class = views.get(view_name)
        if view_class:
            view_class(self.content_frame, self).pack(fill="both", expand=True)

    def _logout(self):
        """Выход из системы."""
        self.current_user = None
        self._clear_container()
        self.show_login()

    def _clear_container(self):
        """Очистить контейнер."""
        for widget in self.container.winfo_children():
            widget.destroy()

    def on_closing(self):
        """Обработка закрытия приложения."""
        if self.session:
            self.session.close()
        self.destroy()


def main():
    """Точка входа."""
    setup_appearance()
    app = AdminApp()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()


# ЭТО ВАЖНО! Без этого блока приложение не запустится
if __name__ == "__main__":
    main()