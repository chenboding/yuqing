import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

# Initialize extensions
db = SQLAlchemy()
login_manager = LoginManager()


def create_app():
    app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), "..", "static"), template_folder=os.path.join(os.path.dirname(__file__), "..", "templates"))

    # Basic config
    app.config["SECRET_KEY"] = os.environ.get("APP_SECRET_KEY") or "change-this-secret"
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(os.path.dirname(__file__), "..", "app.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # Init extensions
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "main.login"

    # Register routes
    from .routes import bp as main_bp
    app.register_blueprint(main_bp)

    return app


def init_app_data():
    from .models import User, Setting
    # Default admin and settings
    if not User.query.filter_by(username="admin").first():
        admin = User(username="admin", role="admin")
        admin.set_password("admin123")
        db.session.add(admin)
    if not Setting.query.first():
        setting = Setting(app_name="政企智能舆情分析报告生成智能体应用系统", logo_path="/static/logo.svg")
        db.session.add(setting)
    db.session.commit()