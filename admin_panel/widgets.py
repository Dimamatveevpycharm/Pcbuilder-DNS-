"""
Кастомные виджеты для админ-панели.
"""

import customtkinter as ctk
from typing import Callable, Optional, List, Any
from admin_panel.config import COLORS, FONTS


class Toast(ctk.CTkToplevel):
    """Всплывающее уведомление."""

    def __init__(
            self,
            parent,
            message: str,
            type_: str = "info",  # info, success, warning, error
            duration: int = 3000
    ):
        super().__init__(parent)

        self.overrideredirect(True)
        self.attributes("-topmost", True)

        # Цвета по типу
        colors = {
            "info": ("#e0f2fe", "#075985"),
            "success": ("#dcfce7", "#166534"),
            "warning": ("#fef3c7", "#92400e"),
            "error": ("#fee2e2", "#991b1b"),
        }
        bg_color, text_color = colors.get(type_, colors["info"])

        self.configure(fg_color=bg_color)

        # Контент
        frame = ctk.CTkFrame(self, fg_color=bg_color, corner_radius=8)
        frame.pack(padx=2, pady=2, fill="both", expand=True)

        label = ctk.CTkLabel(
            frame,
            text=message,
            font=FONTS["body"],
            text_color=text_color,
            wraplength=300
        )
        label.pack(padx=20, pady=15)

        # Позиционирование
        self.update_idletasks()
        parent_x = parent.winfo_rootx()
        parent_y = parent.winfo_rooty()
        parent_width = parent.winfo_width()

        x = parent_x + parent_width - self.winfo_width() - 20
        y = parent_y + 20

        self.geometry(f"+{x}+{y}")

        # Автозакрытие
        self.after(duration, self.destroy)


class ConfirmDialog(ctk.CTkToplevel):
    """Диалог подтверждения действия."""

    def __init__(
            self,
            parent,
            title: str,
            message: str,
            on_confirm: Callable,
            confirm_text: str = "Подтвердить",
            cancel_text: str = "Отмена",
            danger: bool = False
    ):
        super().__init__(parent)

        self.title(title)
        self.geometry("400x200")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.on_confirm = on_confirm

        # Центрирование
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - 400) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - 200) // 2
        self.geometry(f"+{x}+{y}")

        # Контент
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=30, pady=30)

        ctk.CTkLabel(
            frame,
            text=message,
            font=FONTS["body"],
            wraplength=340
        ).pack(pady=(0, 30))

        # Кнопки
        btn_frame = ctk.CTkFrame(frame, fg_color="transparent")
        btn_frame.pack(fill="x")

        ctk.CTkButton(
            btn_frame,
            text=cancel_text,
            font=FONTS["body"],
            fg_color="transparent",
            border_width=1,
            border_color=COLORS["border"],
            text_color=COLORS["text"],
            hover_color=COLORS["bg"],
            command=self.destroy
        ).pack(side="left", expand=True, padx=(0, 10))

        ctk.CTkButton(
            btn_frame,
            text=confirm_text,
            font=FONTS["body"],
            fg_color=COLORS["danger"] if danger else COLORS["primary"],
            hover_color="#b91c1c" if danger else COLORS["primary_hover"],
            command=self._confirm
        ).pack(side="left", expand=True)

    def _confirm(self):
        self.on_confirm()
        self.destroy()


class DataTable(ctk.CTkScrollableFrame):
    """Таблица с данными."""

    def __init__(
            self,
            parent,
            columns: List[dict],  # [{"key": str, "title": str, "width": int}]
            data: List[dict] = None,
            on_row_click: Callable = None,
            **kwargs
    ):
        super().__init__(parent, **kwargs)

        self.columns = columns
        self.on_row_click = on_row_click
        self.rows = []

        # Заголовки
        self.header_frame = ctk.CTkFrame(self, fg_color=COLORS["bg"], corner_radius=0)
        self.header_frame.pack(fill="x", padx=1, pady=(0, 1))

        for col in columns:
            ctk.CTkLabel(
                self.header_frame,
                text=col["title"],
                font=FONTS["small_bold"],
                text_color=COLORS["text_muted"],
                width=col.get("width", 100),
                anchor="w"
            ).pack(side="left", padx=10, pady=8)

        # Контейнер для строк
        self.rows_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.rows_frame.pack(fill="both", expand=True)

        if data:
            self.set_data(data)

    def set_data(self, data: List[dict]):
        """Установить данные таблицы."""
        # Очищаем существующие строки
        for row in self.rows:
            row.destroy()
        self.rows = []

        # Создаём новые строки
        for i, item in enumerate(data):
            row_frame = ctk.CTkFrame(
                self.rows_frame,
                fg_color=COLORS["card"],
                corner_radius=0
            )
            row_frame.pack(fill="x", pady=(0, 1))

            if self.on_row_click:
                row_frame.bind("<Button-1>", lambda e, d=item: self.on_row_click(d))
                row_frame.configure(cursor="hand2")

            for col in self.columns:
                value = item.get(col["key"], "")

                # Специальная обработка для разных типов
                if col.get("render"):
                    widget = col["render"](row_frame, value, item)
                    widget.pack(side="left", padx=10, pady=8)
                else:
                    label = ctk.CTkLabel(
                        row_frame,
                        text=str(value),
                        font=FONTS["body"],
                        width=col.get("width", 100),
                        anchor="w"
                    )
                    label.pack(side="left", padx=10, pady=8)

                    if self.on_row_click:
                        label.bind("<Button-1>", lambda e, d=item: self.on_row_click(d))
                        label.configure(cursor="hand2")

            self.rows.append(row_frame)

    def clear(self):
        """Очистить таблицу."""
        for row in self.rows:
            row.destroy()
        self.rows = []


class SearchEntry(ctk.CTkFrame):
    """Поле поиска с иконкой."""

    def __init__(
            self,
            parent,
            placeholder: str = "Поиск...",
            on_search: Callable = None,
            **kwargs
    ):
        super().__init__(parent, fg_color="transparent", **kwargs)

        self.on_search = on_search

        self.entry = ctk.CTkEntry(
            self,
            placeholder_text=placeholder,
            font=FONTS["body"],
            height=36,
            corner_radius=8
        )
        self.entry.pack(side="left", fill="x", expand=True)

        if on_search:
            self.entry.bind("<Return>", lambda e: on_search(self.entry.get()))
            self.entry.bind("<KeyRelease>", lambda e: on_search(self.entry.get()))

    def get(self) -> str:
        return self.entry.get()

    def clear(self):
        self.entry.delete(0, "end")


class StatusBadge(ctk.CTkFrame):
    """Бейдж статуса."""

    def __init__(
            self,
            parent,
            text: str,
            color: str = None,
            **kwargs
    ):
        # Определяем цвета
        bg_colors = {
            "success": "#dcfce7",
            "warning": "#fef3c7",
            "danger": "#fee2e2",
            "info": "#e0f2fe",
            "primary": "#dbeafe",
        }
        text_colors = {
            "success": "#166534",
            "warning": "#92400e",
            "danger": "#991b1b",
            "info": "#075985",
            "primary": "#1e40af",
        }

        bg = bg_colors.get(color, "#f1f5f9")
        fg = text_colors.get(color, "#475569")

        super().__init__(parent, fg_color=bg, corner_radius=4, **kwargs)

        ctk.CTkLabel(
            self,
            text=text,
            font=FONTS["small_bold"],
            text_color=fg
        ).pack(padx=8, pady=2)


class StatCard(ctk.CTkFrame):
    """Карточка статистики."""

    def __init__(
            self,
            parent,
            title: str,
            value: str,
            subtitle: str = None,
            icon: str = None,
            color: str = None,
            **kwargs
    ):
        super().__init__(parent, fg_color=COLORS["card"], corner_radius=12, **kwargs)

        # Иконка
        if icon:
            ctk.CTkLabel(
                self,
                text=icon,
                font=("Segoe UI", 28)
            ).pack(anchor="w", padx=20, pady=(20, 5))

        # Заголовок
        ctk.CTkLabel(
            self,
            text=title,
            font=FONTS["small"],
            text_color=COLORS["text_muted"]
        ).pack(anchor="w", padx=20, pady=(10 if not icon else 0, 0))

        # Значение
        ctk.CTkLabel(
            self,
            text=value,
            font=FONTS["heading_large"],
            text_color=color or COLORS["text"]
        ).pack(anchor="w", padx=20)

        # Подзаголовок
        if subtitle:
            ctk.CTkLabel(
                self,
                text=subtitle,
                font=FONTS["small"],
                text_color=COLORS["text_muted"]
            ).pack(anchor="w", padx=20, pady=(0, 20))
        else:
            ctk.CTkFrame(self, height=20, fg_color="transparent").pack()


class TabView(ctk.CTkFrame):
    """Кастомные табы."""

    def __init__(self, parent, tabs: List[str], **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)

        self.tabs = tabs
        self.buttons = []
        self.frames = {}
        self.current_tab = None

        # Панель вкладок
        self.tab_bar = ctk.CTkFrame(self, fg_color=COLORS["card"], corner_radius=8)
        self.tab_bar.pack(fill="x", pady=(0, 15))

        for tab in tabs:
            btn = ctk.CTkButton(
                self.tab_bar,
                text=tab,
                font=FONTS["body"],
                fg_color="transparent",
                text_color=COLORS["text_muted"],
                hover_color=COLORS["bg"],
                corner_radius=6,
                command=lambda t=tab: self.select_tab(t)
            )
            btn.pack(side="left", padx=5, pady=5)
            self.buttons.append((tab, btn))

            # Фрейм контента
            frame = ctk.CTkFrame(self, fg_color="transparent")
            self.frames[tab] = frame

        # Выбираем первую вкладку
        if tabs:
            self.select_tab(tabs[0])

    def select_tab(self, tab_name: str):
        """Выбрать вкладку."""
        if self.current_tab == tab_name:
            return

        # Скрываем текущий фрейм
        if self.current_tab and self.current_tab in self.frames:
            self.frames[self.current_tab].pack_forget()

        # Обновляем стили кнопок
        for name, btn in self.buttons:
            if name == tab_name:
                btn.configure(
                    fg_color=COLORS["primary"],
                    text_color="white"
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=COLORS["text_muted"]
                )

        # Показываем новый фрейм
        self.frames[tab_name].pack(fill="both", expand=True)
        self.current_tab = tab_name

    def get_frame(self, tab_name: str) -> ctk.CTkFrame:
        """Получить фрейм вкладки."""
        return self.frames.get(tab_name)