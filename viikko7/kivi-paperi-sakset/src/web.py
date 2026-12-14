import os
import sys
from pathlib import Path

from flask import Flask, render_template

SRC_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SRC_DIR.parent

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

GAME_MODES = (
    ("a", "Ihmistä vastaan"),
    ("b", "Tekoälyä vastaan"),
    ("c", "Parannettua tekoälyä vastaan"),
)


def create_app(test_config=None):
    app = Flask(
        __name__,
        template_folder=str(PROJECT_ROOT / "templates"),
        static_folder=str(PROJECT_ROOT / "static"),
    )
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key")
    if test_config:
        app.config.update(test_config)

    @app.get("/")
    def index():
        return render_template("index.html", modes=GAME_MODES)

    return app


if __name__ == "__main__":
    create_app().run(debug=True)
