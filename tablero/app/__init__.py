import os
from flask import Flask

from .controllers.rutas import bp as main_bp


def create_app():
    """Crea y configura la aplicación Flask."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    template_folder = os.path.join(base_dir, "app", "views", "templates")
    static_folder = os.path.join(base_dir, "app", "static")

    app = Flask(__name__,
                template_folder=template_folder,
                static_folder=static_folder)
    app.register_blueprint(main_bp)
    return app
