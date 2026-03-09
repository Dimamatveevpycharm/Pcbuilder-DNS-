"""
Главные маршруты.
"""

from flask import Blueprint, render_template
from flask_login import current_user

from common.database import db
from common.models import Component, Category, Build

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """Главная страница."""
    # Получаем шаблоны сборок
    templates = db.session.query(Build).filter_by(
        is_template=True
    ).order_by(Build.build_type).limit(6).all()

    # Популярные компоненты (для витрины)
    popular_components = db.session.query(Component).filter(
        Component.is_active == True,
        Component.stock > 0
    ).order_by(Component.price.desc()).limit(8).all()

    return render_template(
        "index.html",
        templates=templates,
        popular_components=popular_components
    )


@main_bp.route("/catalog")
def catalog():
    """Каталог компонентов."""
    categories = db.session.query(Category).order_by(Category.sort_order).all()

    components_by_category = {}
    for cat in categories:
        components = db.session.query(Component).filter_by(
            category_id=cat.id,
            is_active=True
        ).filter(Component.stock > 0).order_by(Component.price).all()
        components_by_category[cat.code] = {
            "category": cat,
            "components": components
        }

    return render_template(
        "catalog.html",
        categories=categories,
        components_by_category=components_by_category
    )


@main_bp.route("/component/<int:component_id>")
def component_detail(component_id: int):
    """Страница компонента."""
    component = db.session.query(Component).filter_by(
        id=component_id,
        is_active=True
    ).first_or_404()

    return render_template("component_detail.html", component=component)