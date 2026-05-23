from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_mail import Mail
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

db = SQLAlchemy()
jwt = JWTManager()
mail = Mail()
limiter = Limiter(key_func=get_remote_address)


def create_app(config_name="development"):
    app = Flask(__name__)

    # Load config
    from config.settings import config_map
    app.config.from_object(config_map[config_name])

    # Init extensions
    db.init_app(app)
    jwt.init_app(app)
    mail.init_app(app)
    limiter.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": app.config["ALLOWED_ORIGINS"]}})

    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.meals import meals_bp
    from app.routes.macros import macros_bp
    from app.routes.water import water_bp
    from app.routes.weight import weight_bp
    from app.routes.reports import reports_bp
    from app.routes.ai import ai_bp
    from app.routes.admin import admin_bp

    app.register_blueprint(auth_bp,    prefix="/api/auth")
    app.register_blueprint(meals_bp,   url_prefix="/api/meals")
    app.register_blueprint(macros_bp,  url_prefix="/api/macros")
    app.register_blueprint(water_bp,   url_prefix="/api/water")
    app.register_blueprint(weight_bp,  url_prefix="/api/weight")
    app.register_blueprint(reports_bp, url_prefix="/api/reports")
    app.register_blueprint(ai_bp,      url_prefix="/api/ai")
    app.register_blueprint(admin_bp,   url_prefix="/api/admin")

    # JWT token blocklist check
    from app.utils.jwt_helpers import check_if_token_revoked
    jwt.token_in_blocklist_loader(check_if_token_revoked)

    # Create tables
    with app.app_context():
        db.create_all()

    return app
