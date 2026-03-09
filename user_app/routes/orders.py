"""
Маршруты для работы с заказами.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from common.database import db
from common.models import Order, OrderStatusInfo
from common.services.order_service import OrderService

orders_bp = Blueprint("orders", __name__)


@orders_bp.route("/")
@login_required
def index():
    """Список заказов пользователя."""
    order_service = OrderService(db.session)
    orders = order_service.get_user_orders(current_user.id)

    return render_template("orders/index.html", orders=orders)


@orders_bp.route("/<int:order_id>")
@login_required
def detail(order_id: int):
    """Детали заказа."""
    order_service = OrderService(db.session)
    order = order_service.get_order(order_id)

    if not order:
        flash("Заказ не найден", "error")
        return redirect(url_for("orders.index"))

    if order.user_id != current_user.id:
        flash("Нет доступа к этому заказу", "error")
        return redirect(url_for("orders.index"))

    return render_template("orders/detail.html", order=order)


@orders_bp.route("/<int:order_id>/cancel", methods=["POST"])
@login_required
def cancel(order_id: int):
    """Отмена заказа."""
    order_service = OrderService(db.session)
    order = order_service.get_order(order_id)

    if not order:
        flash("Заказ не найден", "error")
        return redirect(url_for("orders.index"))

    if order.user_id != current_user.id:
        flash("Нет доступа к этому заказу", "error")
        return redirect(url_for("orders.index"))

    # Можно отменить только pending или confirmed
    if order.status not in ["pending", "confirmed"]:
        flash("Этот заказ уже нельзя отменить", "error")
        return redirect(url_for("orders.detail", order_id=order_id))

    reason = request.form.get("reason", "Отменено клиентом")

    try:
        order_service.cancel_order(order_id, current_user.id, reason)
        flash("Заказ отменён", "info")
    except ValueError as e:
        flash(str(e), "error")

    return redirect(url_for("orders.detail", order_id=order_id))


@orders_bp.route("/track")
def track():
    """Отслеживание заказа по номеру (без авторизации)."""
    order_number = request.args.get("number", "").strip()

    if not order_number:
        return render_template("orders/track.html", order=None)

    order_service = OrderService(db.session)
    order = order_service.get_order_by_number(order_number)

    return render_template("orders/track.html", order=order, searched=True)