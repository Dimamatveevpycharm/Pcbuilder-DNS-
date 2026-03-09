"""
Маршруты (контроллеры) веб-приложения.
Обрабатывают HTTP-запросы и возвращают HTML-страницы.
"""

from flask import Flask, render_template, request, redirect, url_for, flash

from common.database import db
from common.models import Component, ComponentType, Order
from common.services.builder import ConcretePCBuilder, Director
from common.services.order_service import OrderService


def register_routes(app: Flask) -> None:
    """
    Регистрация всех маршрутов приложения.
    """

    @app.route("/")
    def index():
        """Главная страница"""
        return render_template("index.html")

    @app.route("/builder", methods=["GET", "POST"])
    def builder():
        """
        Страница конструктора ПК.
        GET: Отображает форму с выбором компонентов
        POST: Перенаправляет на /assemble
        """
        if request.method == "POST":
            return redirect(url_for("assemble", **request.form.to_dict()))

        # Получаем компоненты из БД, сгруппированные по типам
        components_by_type = {}
        for comp_type in ComponentType.all_types():
            components = db.session.query(Component).filter_by(
                type=comp_type
            ).filter(
                Component.stock > 0
            ).all()
            components_by_type[comp_type] = components

        return render_template("builder.html", components=components_by_type)

    @app.route("/assemble")
    def assemble():
        """
        Обработчик сборки компьютера.
        Использует Builder Pattern для создания заказа.
        """
        try:
            # Получаем ID компонентов из query параметров
            component_ids = {
                "cpu": request.args.get("cpu", type=int),
                "gpu": request.args.get("gpu", type=int),
                "ram": request.args.get("ram", type=int),
                "ssd": request.args.get("ssd", type=int),
                "case": request.args.get("case", type=int),
                "psu": request.args.get("psu", type=int),
            }

            # Фильтруем None значения (GPU опциональна)
            component_ids = {k: v for k, v in component_ids.items() if v is not None}

            # Проверяем обязательные компоненты
            required = ["cpu", "ram", "ssd", "case", "psu"]
            missing = [comp for comp in required if comp not in component_ids]
            if missing:
                flash(f"Не выбраны обязательные компоненты: {', '.join(missing)}", "error")
                return redirect(url_for("builder"))

            # Создаем строителя и директора
            builder_obj = ConcretePCBuilder(db.session)
            director = Director(builder_obj)

            # Собираем компьютер через Director
            pc_product = director.build_custom_pc(component_ids)

            # Создаем заказ через сервис
            order_service = OrderService(db.session)
            order = order_service.create_order_from_pc(
                pc_product=pc_product,
                user_id=None  # Гостевой заказ
            )

            flash(f"Заказ #{order.id} успешно создан!", "success")
            return redirect(url_for("success", order_id=order.id))

        except ValueError as e:
            flash(f"Ошибка: {str(e)}", "error")
            return redirect(url_for("builder"))

        except Exception as e:
            db.session.rollback()
            flash(f"Произошла ошибка: {str(e)}", "error")
            return redirect(url_for("builder"))

    @app.route("/success/<int:order_id>")
    def success(order_id: int):
        """Страница успешного оформления заказа."""
        order = db.session.query(Order).filter_by(id=order_id).first()

        if not order:
            flash("Заказ не найден", "error")
            return redirect(url_for("index"))

        return render_template("success.html", order=order)

    @app.errorhandler(404)
    def page_not_found(e):
        """Обработчик ошибки 404"""
        return render_template("index.html"), 404