import os

from flask import Flask

from config import Config
from app.auth import auth_bp, login_manager as auth_login_manager
from app.finance import finance_bp


def create_app():
    template_dir = os.path.join(os.path.dirname(__file__), "templates")
    static_dir = os.path.join(os.path.dirname(__file__), "static")
    app = Flask(__name__, template_folder=template_dir, static_folder=static_dir)
    app.config.from_object(Config)
    auth_login_manager.init_app(app)
    auth_login_manager.login_view = "auth.login"
    auth_login_manager.login_message = "Log in to access your finance dashboard."
    app.register_blueprint(auth_bp)
    app.register_blueprint(finance_bp)
    return app
