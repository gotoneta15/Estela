import os
from flask import Flask

from .controllers.rutas import bp


def create_app():
    """Crea la aplicación Flask, registra rutas y apunta a templates y static."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    app = Flask(
        __name__,
        template_folder=os.path.join(base_dir, "views", "templates"),
        static_folder=os.path.join(base_dir, "static"),
    )
    app.register_blueprint(bp)
    return app
