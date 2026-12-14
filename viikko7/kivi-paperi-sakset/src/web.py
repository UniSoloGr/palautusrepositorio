import os
import secrets
import sys
from pathlib import Path
from uuid import uuid4

from flask import Flask, abort, redirect, render_template, request, session, url_for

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

MOVE_LABELS = dict(MOVES)


def _opponent_label(mode):
    return "Pelaaja 2" if mode == "a" else "Tekoäly"


def _turn_prompt(game_state):
    if game_state["mode"] == "a":
        if game_state["pending_p1_move"] is None:
            return "Ensimmäisen pelaajan vuoro"
        return "Toisen pelaajan vuoro"
    return "Valitse siirtosi"


def _match_winner_banner(game_state):
    tuomari = game_state["tuomari"]
    if not tuomari.onko_peli_ohi():
        return None
    if tuomari.ekan_pisteet > tuomari.tokan_pisteet:
        return "Pelaaja 1 voitti pelin!"
    return f"{_opponent_label(game_state['mode'])} voitti pelin!"


def _record_round(game_state, p1_move, p2_move):
    tuomari = game_state["tuomari"]
    before = (tuomari.ekan_pisteet, tuomari.tokan_pisteet, tuomari.tasapelit)
    tuomari.kirjaa_siirto(p1_move, p2_move)

    if tuomari.ekan_pisteet > before[0]:
        outcome = "Pelaaja 1 voitti!"
    elif tuomari.tokan_pisteet > before[1]:
        outcome = f"{_opponent_label(game_state['mode'])} voitti!"
    else:
        outcome = "Tasapeli!"

    round_entry = {
        "round_number": len(game_state["history"]) + 1,
        "p1_move": p1_move,
        "p2_move": p2_move,
        "p1_label": MOVE_LABELS[p1_move],
        "p2_label": MOVE_LABELS[p2_move],
        "outcome": outcome,
    }
    game_state["history"].append(round_entry)

    if tuomari.onko_peli_ohi():
        game_state["ended"] = True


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
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    if test_config:
        app.config.update(test_config)

    game_sessions = {}

    def get_csrf_token():
        token = session.get("csrf_token")
        if not token:
            token = secrets.token_urlsafe(32)
            session["csrf_token"] = token
        return token

    app.jinja_env.globals["csrf_token"] = get_csrf_token

    @app.before_request
    def verify_csrf():
        if request.method == "POST":
            expected = session.get("csrf_token")
            submitted = request.form.get("csrf_token") or ""
            if not expected or not secrets.compare_digest(expected, submitted):
                abort(400)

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

    @app.route("/peli", methods=["GET", "POST"])
    def game():
        game_state = get_current_game()
        if game_state is None:
            return redirect(url_for("index"))

        if request.method == "POST":
            if game_state["ended"]:
                return redirect(url_for("game"))
            move = (request.form.get("move") or "").strip()
            kps = game_state["kps"]
            if kps._onko_ok_siirto(move):
                if game_state["mode"] == "a":
                    if game_state["pending_p1_move"] is None:
                        game_state["pending_p1_move"] = move
                    else:
                        p1_move = game_state["pending_p1_move"]
                        game_state["pending_p1_move"] = None
                        _record_round(game_state, p1_move, move)
                else:
                    ai_move = kps._toisen_siirto(move)
                    _record_round(game_state, move, ai_move)
            return redirect(url_for("game"))

        awaiting_p2 = game_state["pending_p1_move"] is not None
        latest_round = game_state["history"][-1] if game_state["history"] else None
        return render_template(
            "game.html",
            mode=game_state["mode"],
            mode_label=MODE_LABELS[game_state["mode"]],
            opponent_label=_opponent_label(game_state["mode"]),
            tuomari=game_state["tuomari"],
            win_target=game_state["tuomari"].voitto_raja,
            win_lead=game_state["tuomari"].voitto_ero,
            match_winner=_match_winner_banner(game_state),
            turn_prompt=_turn_prompt(game_state),
            awaiting_p2=awaiting_p2,
            moves=MOVES,
            last_round=None if awaiting_p2 else latest_round,
            history=game_state["history"],
            ended=game_state["ended"],
        )

    @app.post("/peli/lopeta")
    def end_game():
        game_state = get_current_game()
        if game_state is None:
            return redirect(url_for("index"))

        game_state["ended"] = True
        game_state["pending_p1_move"] = None
        return redirect(url_for("game"))

    @app.post("/peli/uusi")
    def restart_game():
        game_state = get_current_game()
        if game_state is None:
            return redirect(url_for("index"))

        game_sessions[session["session_id"]] = _new_game_state(game_state["mode"])
        return redirect(url_for("game"))

    return app


if __name__ == "__main__":
    create_app().run(debug=os.environ.get("FLASK_DEBUG") == "1")
