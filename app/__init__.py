from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_wtf import CSRFProtect
from flask_babel import Babel
from flask import session
import os

db = SQLAlchemy()
migrate = Migrate()
babel = Babel()

def get_locale():
    return session.get("lang", "en")

def create_app():
    app = Flask(__name__)
    
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "1234567890")
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["APP_SESSION_BOOT_ID"] = os.urandom(16).hex()

    CSRFProtect(app)

    babel.init_app(app, locale_selector=get_locale)

    db.init_app(app)

    with app.app_context():
        from . import models

    migrate.init_app(app, db)

    from .routes import main_bp

    app.register_blueprint(main_bp)

    return app

