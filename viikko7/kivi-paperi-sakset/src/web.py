import os
import sys
from pathlib import Path
from uuid import uuid4

from flask import Flask, redirect, render_template, request, session, url_for

SRC_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SRC_DIR.parent

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from kps import KPSParempiTekoaly, KPSPelaajaVsPelaaja, KPSTekoaly
from tuomari import Tuomari
from user_input import IO

GAME_MODES = (
    ("a", "Ihmistä vastaan"),
    ("b", "Tekoälyä vastaan"),
    ("c", "Parannettua tekoälyä vastaan"),
)

MODE_FACTORIES = {
    "a": lambda: KPSPelaajaVsPelaaja(IO()),
    "b": lambda: KPSTekoaly(IO()),
    "c": lambda: KPSParempiTekoaly(IO()),
}

MODE_LABELS = dict(GAME_MODES)

MOVES = (
    ("k", "Kivi"),
    ("p", "Paperi"),
    ("s", "Sakset"),
)


def _opponent_label(mode):
    return "Pelaaja 2" if mode == "a" else "Tekoäly"


def _turn_prompt(game_state):
    if game_state["mode"] == "a":
        if game_state["pending_p1_move"] is None:
            return "Ensimmäisen pelaajan vuoro"
        return "Toisen pelaajan vuoro"
    return "Valitse siirtosi"


def _new_game_state(mode):
    return {
        "mode": mode,
        "tuomari": Tuomari(),
        "kps": MODE_FACTORIES[mode](),
        "pending_p1_move": None,
        "history": [],
        "ended": False,
    }


def create_app(test_config=None):
    app = Flask(
        __name__,
        template_folder=str(PROJECT_ROOT / "templates"),
        static_folder=str(PROJECT_ROOT / "static"),
    )
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key")
    if test_config:
        app.config.update(test_config)

    game_sessions = {}

    def get_current_game():
        session_id = session.get("session_id")
        if not session_id:
            return None
        return game_sessions.get(session_id)

    @app.route("/", methods=["GET", "POST"])
    def index():
        if request.method == "POST":
            mode = (request.form.get("mode") or "").strip()
            if mode not in MODE_FACTORIES:
                return (
                    render_template(
                        "index.html",
                        modes=GAME_MODES,
                        error="Virheellinen pelimuoto.",
                    ),
                    400,
                )
            old_session_id = session.get("session_id")
            if old_session_id:
                game_sessions.pop(old_session_id, None)
            session_id = uuid4().hex
            session["session_id"] = session_id
            game_sessions[session_id] = _new_game_state(mode)
            return redirect(url_for("game"))

        return render_template("index.html", modes=GAME_MODES)

    @app.get("/peli")
    def game():
        game_state = get_current_game()
        if game_state is None:
            return redirect(url_for("index"))

        return render_template(
            "game.html",
            mode=game_state["mode"],
            mode_label=MODE_LABELS[game_state["mode"]],
            opponent_label=_opponent_label(game_state["mode"]),
            tuomari=game_state["tuomari"],
            turn_prompt=_turn_prompt(game_state),
            moves=MOVES,
        )

    return app


if __name__ == "__main__":
    create_app().run(debug=True)
