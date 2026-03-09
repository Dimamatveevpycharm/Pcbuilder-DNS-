"""
Маршруты аутентификации.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

from common.database import db
from common.models import User

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Страница входа."""
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        remember = request.form.get("remember", False)

        user = db.session.query(User).filter(
            (User.username == username) | (User.email == username)
        ).first()

        if user and check_password_hash(user.password_hash, password):
            if not user.is_active:
                flash("Ваш аккаунт заблокирован", "error")
                return render_template("auth/login.html")

            login_user(user, remember=remember)
            user.last_login = datetime.utcnow()
            db.session.commit()

            flash(f"Добро пожаловать, {user.username}!", "success")

            next_page = request.args.get("next")
            return redirect(next_page or url_for("main.index"))
        else:
            flash("Неверное имя пользователя или пароль", "error")

    return render_template("auth/login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Страница регистрации."""
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        password_confirm = request.form.get("password_confirm", "")
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        phone = request.form.get("phone", "").strip()

        errors = []

        # Валидация
        if len(username) < 3:
            errors.append("Имя пользователя должно быть не менее 3 символов")

        if "@" not in email or "." not in email:
            errors.append("Введите корректный email")

        if len(password) < 6:
            errors.append("Пароль должен быть не менее 6 символов")

        if password != password_confirm:
            errors.append("Пароли не совпадают")

        # Проверка уникальности
        if db.session.query(User).filter_by(username=username).first():
            errors.append("Пользователь с таким именем уже существует")

        if db.session.query(User).filter_by(email=email).first():
            errors.append("Пользователь с таким email уже существует")

        if errors:
            for error in errors:
                flash(error, "error")
            return render_template("auth/register.html")

        # Создание пользователя
        user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            first_name=first_name or None,
            last_name=last_name or None,
            phone=phone or None,
            role="user",
            is_active_user=True  # Используем is_active_user вместо is_active
        )
        db.session.add(user)
        db.session.commit()

        flash("Регистрация успешна! Теперь вы можете войти.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")


@auth_bp.route("/logout")
@login_required
def logout():
    """Выход из системы."""
    logout_user()
    flash("Вы вышли из системы", "info")
    return redirect(url_for("main.index"))