"""
Маршруты конструктора ПК.
"""

import io
import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, send_file
from flask_login import login_required, current_user

from common.database import db
from common.models import Component, Category, Build, BuildItem
from common.services.build_service import BuildService
from common.services.compatibility import CompatibilityChecker

builder_bp = Blueprint("builder", __name__)


# ==================== PDF ГЕНЕРАЦИЯ ====================

def _register_pdf_font():
    """Регистрация шрифта с поддержкой кириллицы."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    font_candidates = [
        ("Arial", "C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
        ("Arial", "C:\\Windows\\Fonts\\arial.ttf", "C:\\Windows\\Fonts\\arialbd.ttf"),
        ("DejaVuSans", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("DejaVuSans", "/usr/share/fonts/TTF/DejaVuSans.ttf",
         "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"),
    ]

    for name, regular, bold in font_candidates:
        if os.path.exists(regular):
            try:
                pdfmetrics.registerFont(TTFont(name, regular))
                if os.path.exists(bold):
                    pdfmetrics.registerFont(TTFont(f"{name}-Bold", bold))
                else:
                    pdfmetrics.registerFont(TTFont(f"{name}-Bold", regular))
                return name, f"{name}-Bold"
            except Exception:
                continue

    return "Helvetica", "Helvetica-Bold"


def generate_build_pdf(build):
    """Генерация PDF-файла со сборкой."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.pdfgen import canvas

    font, font_bold = _register_pdf_font()

    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    BUILD_TYPES = {
        "gaming": "Игровой",
        "office": "Офисный",
        "workstation": "Рабочая станция",
        "custom": "Пользовательский",
    }

    y = height - 50

    # Заголовок
    c.setFont(font_bold, 22)
    c.drawString(40, y, "Конфигурация ПК")
    y -= 30

    c.setFont(font_bold, 16)
    c.drawString(40, y, build.name)
    y -= 25

    # Мета-информация
    c.setFont(font, 11)
    c.setFillColor(colors.HexColor("#555555"))
    c.drawString(40, y, f"Тип: {BUILD_TYPES.get(build.build_type, build.build_type)}")
    y -= 16
    if build.description:
        c.drawString(40, y, f"Описание: {build.description[:80]}")
        y -= 16
    c.drawString(40, y, f"Дата: {build.updated_at.strftime('%d.%m.%Y %H:%M')} (МСК)")
    y -= 30

    # Разделитель
    c.setStrokeColor(colors.HexColor("#cccccc"))
    c.line(40, y, width - 40, y)
    y -= 20

    # Заголовок таблицы
    c.setFillColor(colors.HexColor("#f5f5f5"))
    c.rect(40, y - 5, width - 80, 22, fill=True, stroke=False)
    c.setFillColor(colors.HexColor("#333333"))
    c.setFont(font_bold, 10)
    c.drawString(45, y, "Категория")
    c.drawString(170, y, "Компонент")
    c.drawString(420, y, "Кол-во")
    c.drawString(470, y, "Цена")
    y -= 25

    # Компоненты
    c.setFont(font, 10)
    c.setFillColor(colors.HexColor("#222222"))

    for item in build.items:
        comp = item.component
        cat_name = comp.category.name if comp.category else "—"

        if y < 80:
            c.showPage()
            y = height - 50
            c.setFont(font, 10)
            c.setFillColor(colors.HexColor("#222222"))

        c.drawString(45, y, cat_name[:20])
        c.drawString(170, y, comp.name[:42])
        c.drawString(435, y, str(item.quantity))
        price_str = f"{comp.price * item.quantity:,.0f} руб.".replace(",", " ")
        c.drawString(470, y, price_str)
        y -= 18

    # Разделитель
    y -= 5
    c.setStrokeColor(colors.HexColor("#333333"))
    c.line(40, y, width - 40, y)
    y -= 25

    # Итого
    c.setFont(font_bold, 14)
    c.setFillColor(colors.HexColor("#111111"))
    total_str = f"{build.total_price:,.0f} руб.".replace(",", " ")
    c.drawString(40, y, f"Итого: {total_str}")
    y -= 22

    c.setFont(font, 11)
    c.drawString(40, y, f"Энергопотребление: ~{build.total_tdp} W")
    y -= 25

    # Совместимость
    if build.compatibility_ok:
        c.setFillColor(colors.HexColor("#28a745"))
        c.setFont(font_bold, 11)
        c.drawString(40, y, "Все компоненты совместимы")
    else:
        c.setFillColor(colors.HexColor("#dc3545"))
        c.setFont(font_bold, 11)
        c.drawString(40, y, "Есть проблемы совместимости!")
        y -= 18
        c.setFont(font, 9)
        if build.compatibility_notes:
            for note in build.compatibility_notes[:5]:
                c.drawString(50, y, f"- {note.get('message', '')[:70]}")
                y -= 14

    # Футер
    c.setFillColor(colors.HexColor("#aaaaaa"))
    c.setFont(font, 8)
    c.drawString(40, 30, "PC Builder — сгенерировано автоматически")
    c.drawRightString(width - 40, 30, build.updated_at.strftime("%d.%m.%Y"))

    c.save()
    buffer.seek(0)
    return buffer


# ==================== МАРШРУТЫ ====================

@builder_bp.route("/")
@login_required
def index():
    """Страница конструктора — список сборок пользователя."""
    build_service = BuildService(db.session)

    user_builds = build_service.get_user_builds(current_user.id)
    templates = build_service.get_templates()

    return render_template(
        "builder/index.html",
        user_builds=user_builds,
        templates=templates
    )


@builder_bp.route("/new", methods=["GET", "POST"])
@login_required
def new_build():
    """Создание новой сборки."""
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        build_type = request.form.get("build_type", "custom")
        description = request.form.get("description", "").strip()

        if not name:
            flash("Введите название сборки", "error")
            return render_template("builder/new.html")

        build_service = BuildService(db.session)
        build = build_service.create_build(
            user_id=current_user.id,
            name=name,
            build_type=build_type,
            description=description
        )

        flash("Сборка создана!", "success")
        return redirect(url_for("builder.edit", build_id=build.id))

    return render_template("builder/new.html")


@builder_bp.route("/from-template/<int:template_id>")
@login_required
def from_template(template_id: int):
    """Создать сборку из шаблона."""
    build_service = BuildService(db.session)

    try:
        build = build_service.clone_build(
            build_id=template_id,
            user_id=current_user.id
        )
        flash("Сборка создана на основе шаблона!", "success")
        return redirect(url_for("builder.edit", build_id=build.id))
    except ValueError as e:
        flash(str(e), "error")
        return redirect(url_for("builder.index"))


@builder_bp.route("/edit/<int:build_id>")
@login_required
def edit(build_id: int):
    """Редактирование сборки."""
    build_service = BuildService(db.session)
    build = build_service.get_build(build_id)

    if not build:
        flash("Сборка не найдена", "error")
        return redirect(url_for("builder.index"))

    if build.user_id != current_user.id:
        flash("Нет доступа к этой сборке", "error")
        return redirect(url_for("builder.index"))

    # Получаем категории и компоненты
    categories = db.session.query(Category).order_by(Category.sort_order).all()

    components_by_category = {}
    for cat in categories:
        components = db.session.query(Component).filter_by(
            category_id=cat.id,
            is_active=True
        ).order_by(Component.price).all()
        components_by_category[cat.code] = components

    # Компоненты в сборке по категориям
    build_components = {}
    for item in build.items:
        cat_code = item.component.category.code
        if cat_code not in build_components:
            build_components[cat_code] = []
        build_components[cat_code].append(item)

    # Проверка совместимости
    issues = build_service.check_compatibility(build_id)

    return render_template(
        "builder/edit.html",
        build=build,
        categories=categories,
        components_by_category=components_by_category,
        build_components=build_components,
        issues=issues
    )


@builder_bp.route("/edit/<int:build_id>/add", methods=["POST"])
@login_required
def add_component(build_id: int):
    """Добавить компонент в сборку."""
    build_service = BuildService(db.session)
    build = build_service.get_build(build_id)

    if not build or build.user_id != current_user.id:
        return jsonify({"error": "Нет доступа"}), 403

    component_id = request.form.get("component_id", type=int)
    quantity = request.form.get("quantity", 1, type=int)

    try:
        build_service.add_component(build_id, component_id, quantity)
        flash("Компонент добавлен", "success")
    except ValueError as e:
        flash(str(e), "error")

    return redirect(url_for("builder.edit", build_id=build_id))


@builder_bp.route("/edit/<int:build_id>/remove/<int:component_id>", methods=["POST"])
@login_required
def remove_component(build_id: int, component_id: int):
    """Удалить компонент из сборки."""
    build_service = BuildService(db.session)
    build = build_service.get_build(build_id)

    if not build or build.user_id != current_user.id:
        return jsonify({"error": "Нет доступа"}), 403

    build_service.remove_component(build_id, component_id)
    flash("Компонент удалён", "success")

    return redirect(url_for("builder.edit", build_id=build_id))


@builder_bp.route("/edit/<int:build_id>/update-qty", methods=["POST"])
@login_required
def update_quantity(build_id: int):
    """Изменить количество компонента."""
    build_service = BuildService(db.session)
    build = build_service.get_build(build_id)

    if not build or build.user_id != current_user.id:
        return jsonify({"error": "Нет доступа"}), 403

    component_id = request.form.get("component_id", type=int)
    quantity = request.form.get("quantity", type=int)

    try:
        build_service.update_component_quantity(build_id, component_id, quantity)
        flash("Количество обновлено", "success")
    except ValueError as e:
        flash(str(e), "error")

    return redirect(url_for("builder.edit", build_id=build_id))


@builder_bp.route("/delete/<int:build_id>", methods=["POST"])
@login_required
def delete_build(build_id: int):
    """Удалить сборку."""
    build_service = BuildService(db.session)

    try:
        build_service.delete_build(build_id, current_user.id)
        flash("Сборка удалена", "success")
    except ValueError as e:
        flash(str(e), "error")

    return redirect(url_for("builder.index"))


@builder_bp.route("/export/<int:build_id>/pdf")
@login_required
def export_pdf(build_id: int):
    """Экспорт сборки в PDF."""
    build_service = BuildService(db.session)
    build = build_service.get_build(build_id)

    if not build:
        flash("Сборка не найдена", "error")
        return redirect(url_for("builder.index"))

    if build.user_id != current_user.id:
        flash("Нет доступа к этой сборке", "error")
        return redirect(url_for("builder.index"))

    try:
        pdf_buffer = generate_build_pdf(build)
        safe_name = "".join(c if c.isalnum() or c in " _-" else "_" for c in build.name)
        filename = f"build_{build.id}_{safe_name}.pdf"

        return send_file(
            pdf_buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        flash(f"Ошибка генерации PDF: {e}", "error")
        return redirect(url_for("builder.edit", build_id=build_id))


@builder_bp.route("/checkout/<int:build_id>", methods=["GET", "POST"])
@login_required
def checkout(build_id: int):
    """Оформление заказа."""
    build_service = BuildService(db.session)
    build = build_service.get_build(build_id)

    if not build or build.user_id != current_user.id:
        flash("Нет доступа к этой сборке", "error")
        return redirect(url_for("builder.index"))

    if not build.is_complete:
        flash("Сборка неполная. Добавьте все обязательные компоненты.", "error")
        return redirect(url_for("builder.edit", build_id=build_id))

    if not build.compatibility_ok:
        flash("Исправьте проблемы совместимости перед заказом.", "error")
        return redirect(url_for("builder.edit", build_id=build_id))

    if request.method == "POST":
        from common.services.order_service import OrderService

        shipping_address = request.form.get("shipping_address", "").strip()
        customer_notes = request.form.get("customer_notes", "").strip()

        if not shipping_address:
            flash("Укажите адрес доставки", "error")
            return render_template("builder/checkout.html", build=build)

        order_service = OrderService(db.session)

        try:
            order = order_service.create_order_from_build(
                build_id=build_id,
                user_id=current_user.id,
                shipping_address=shipping_address,
                customer_notes=customer_notes
            )
            flash(f"Заказ #{order.order_number} успешно создан!", "success")
            return redirect(url_for("orders.detail", order_id=order.id))
        except ValueError as e:
            flash(str(e), "error")

    return render_template("builder/checkout.html", build=build)