"""CAFE (CAF Editor): natural-language editing of visualization mockups made reliable by
the CAF framework (Control, Avoid, Fix)."""
from flask import Flask

from . import config


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = config.SECRET_KEY
    app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024
    from .routes import bp
    app.register_blueprint(bp)
    return app
