"""
Маршруты профиля пользователя.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

from common.database import db
from common.models import User


profile_bp = Blueprint("profile", __name__)


@profile_bp.route("/")
@login_required
def index():
    """Страница профиля."""
    return render_template("profile/index.html")


@profile_bp.route("/edit", methods=["GET", "POST"])
@login_required
def edit():
    """Редактирование профиля."""
    if request.method == "POST":
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()

        current_user.first_name = first_name or None
        current_user.last_name = last_name or None
        current_user.phone = phone or None
        current_user.address = address or None

        db.session.commit()
        flash("Профиль обновлён", "success")
        return redirect(url_for("profile.index"))

    return render_template("profile/edit.html")


@profile_bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    """Смена пароля."""
    if request.method == "POST":
        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not check_password_hash(current_user.password_hash, current_password):
            flash("Неверный текущий пароль", "error")
            return render_template("profile/change_password.html")

        if len(new_password) < 6:
            flash("Новый пароль должен быть не менее 6 символов", "error")
            return render_template("profile/change_password.html")

        if new_password != confirm_password:
            flash("Пароли не совпадают", "error")
            return render_template("profile/change_password.html")

        current_user.password_hash = generate_password_hash(new_password)
        db.session.commit()

        flash("Пароль изменён", "success")
        return redirect(url_for("profile.index"))

    return render_template("profile/change_password.html")