"""
Точка входа Flask-приложения.
"""

from flask import Flask
from flask_login import LoginManager, UserMixin

from common.database import db, init_db
from common.config import SECRET_KEY, SQLALCHEMY_DATABASE_URI, SQLALCHEMY_TRACK_MODIFICATIONS
from common.models import User

login_manager = LoginManager()


def create_app() -> Flask:
    """Фабрика приложения Flask."""
    app = Flask(__name__)

    # Конфигурация
    app.config["SECRET_KEY"] = SECRET_KEY
    app.config["SQLALCHEMY_DATABASE_URI"] = SQLALCHEMY_DATABASE_URI
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = SQLALCHEMY_TRACK_MODIFICATIONS

    # Инициализация расширений
    db.init_app(app)

    # Настройка Flask-Login
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Пожалуйста, войдите в систему"
    login_manager.login_message_category = "warning"

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.query(User).get(int(user_id))

    # Инициализация БД
    with app.app_context():
        init_db()

    # Регистрация blueprints
    from user_app.routes.main import main_bp
    from user_app.routes.auth import auth_bp
    from user_app.routes.builder import builder_bp
    from user_app.routes.orders import orders_bp
    from user_app.routes.profile import profile_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(builder_bp, url_prefix="/builder")
    app.register_blueprint(orders_bp, url_prefix="/orders")
    app.register_blueprint(profile_bp, url_prefix="/profile")

    # Контекстный процессор для шаблонов
    @app.context_processor
    def utility_processor():
        from common.models import OrderStatusInfo
        return {
            "OrderStatusInfo": OrderStatusInfo
        }

    return app


if __name__ == "__main__":
    app = create_app()
    print("🌐 Веб-приложение запущено на http://127.0.0.1:5000")
    app.run(debug=True, host="127.0.0.1", port=5000)