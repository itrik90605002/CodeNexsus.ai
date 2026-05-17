from pathlib import Path

from dotenv import load_dotenv
from flask import Flask

from .extensions import db


def create_app(config_object: str = "config.Config") -> Flask:
    load_dotenv()

    app = Flask(__name__)
    app.config.from_object(config_object)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["GENERATED_FOLDER"]).mkdir(parents=True, exist_ok=True)

    db.init_app(app)

    from .routes import bp

    app.register_blueprint(bp)

    with app.app_context():
        db.create_all()

    return app
