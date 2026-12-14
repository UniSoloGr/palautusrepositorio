import re

import pytest

from web import create_app


def _extract_csrf_token(html):
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match is not None, "Expected hidden csrf_token input in HTML"
    return match.group(1)


class _CsrfClient:
    def __init__(self, test_client):
        self._client = test_client
        self._token = None

    def get(self, *args, **kwargs):
        return self._client.get(*args, **kwargs)

    def post(self, path, data=None, **kwargs):
        if self._token is None:
            self._token = _extract_csrf_token(self._client.get("/").get_data(as_text=True))
        payload = dict(data or {})
        payload.setdefault("csrf_token", self._token)
        return self._client.post(path, data=payload, **kwargs)


@pytest.fixture
def app():
    return create_app({"TESTING": True, "SECRET_KEY": "test-secret"})


@pytest.fixture
def client(app):
    with app.test_client() as test_client:
        yield _CsrfClient(test_client)


def test_home_page_renders_title_and_game_modes(client):
    response = client.get("/")

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Kivi, Paperi, Sakset" in html
    assert "Ihmistä vastaan" in html
    assert "Tekoälyä vastaan" in html
    assert "Parannettua tekoälyä vastaan" in html


@pytest.mark.parametrize(
    ("mode", "expected_opponent", "expected_prompt"),
    [
        ("a", "Pelaaja 2", "Ensimmäisen pelaajan vuoro"),
        ("b", "Tekoäly", "Valitse siirtosi"),
        ("c", "Tekoäly", "Valitse siirtosi"),
    ],
)
def test_selecting_mode_initializes_session_and_renders_game_page(
    client, mode, expected_opponent, expected_prompt
):
    post_response = client.post("/", data={"mode": mode})

    assert post_response.status_code == 302
    assert post_response.headers["Location"].endswith("/peli")
    assert "Set-Cookie" in post_response.headers

    page = client.get("/peli")
    assert page.status_code == 200
    html = page.get_data(as_text=True)
    assert "Pelaaja 1" in html
    assert expected_opponent in html
    assert "Tasapelit: 0" in html
    assert "0 - 0" in html
    assert expected_prompt in html
    assert 'value="k"' in html
    assert 'value="p"' in html
    assert 'value="s"' in html
    assert "Kivi" in html
    assert "Paperi" in html
    assert "Sakset" in html


def test_get_game_without_session_redirects_to_home(client):
    response = client.get("/peli")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")


def test_invalid_mode_selection_is_rejected(client):
    response = client.post("/", data={"mode": "x"})

    assert response.status_code == 400
    follow_up = client.get("/peli")
    assert follow_up.status_code == 302
    assert follow_up.headers["Location"].endswith("/")


def test_playing_multiple_rounds_against_basic_ai_updates_scores_and_arena(client):
    client.post("/", data={"mode": "b"})

    # Tekoaly plays "p" first: Kivi vs Paperi -> Tekoäly wins
    r1 = client.post("/peli", data={"move": "k"}, follow_redirects=True)
    assert r1.status_code == 200
    html1 = r1.get_data(as_text=True)
    assert "Pelitilanne: 0 - 1" in html1
    assert "Tasapelit: 0" in html1
    assert "Tekoäly voitti!" in html1
    assert 'data-arena-p1="k"' in html1
    assert 'data-arena-p2="p"' in html1

    # Tekoaly plays "s" second: Kivi vs Sakset -> Pelaaja 1 wins
    r2 = client.post("/peli", data={"move": "k"}, follow_redirects=True)
    html2 = r2.get_data(as_text=True)
    assert "Pelitilanne: 1 - 1" in html2
    assert "Tasapelit: 0" in html2
    assert "Pelaaja 1 voitti!" in html2
    assert 'data-arena-p1="k"' in html2
    assert 'data-arena-p2="s"' in html2

    # Tekoaly plays "k" third: Kivi vs Kivi -> Tasapeli
    r3 = client.post("/peli", data={"move": "k"}, follow_redirects=True)
    html3 = r3.get_data(as_text=True)
    assert "Pelitilanne: 1 - 1" in html3
    assert "Tasapelit: 1" in html3
    assert "Tasapeli!" in html3
    assert 'data-arena-p1="k"' in html3
    assert 'data-arena-p2="k"' in html3


def test_playing_rounds_against_improved_ai_updates_scores_and_arena(client):
    client.post("/", data={"mode": "c"})

    # TekoalyParannettu initially plays "k": Paperi vs Kivi -> Pelaaja 1 wins
    r1 = client.post("/peli", data={"move": "p"}, follow_redirects=True)
    assert r1.status_code == 200
    html1 = r1.get_data(as_text=True)
    assert "Pelitilanne: 1 - 0" in html1
    assert "Tasapelit: 0" in html1
    assert "Pelaaja 1 voitti!" in html1
    assert 'data-arena-p1="p"' in html1
    assert 'data-arena-p2="k"' in html1


def test_invalid_move_against_ai_does_not_mutate_scores(client):
    client.post("/", data={"mode": "b"})

    response = client.post("/peli", data={"move": "invalid"}, follow_redirects=True)
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Pelitilanne: 0 - 0" in html
    assert "Tasapelit: 0" in html
    assert "data-arena-p1=" not in html


def test_hot_seat_pvp_hides_player_one_move_until_player_two_submits(client):
    client.post("/", data={"mode": "a"})

    # Player 1 submits "k"
    after_p1 = client.post("/peli", data={"move": "k"}, follow_redirects=True)
    assert after_p1.status_code == 200
    html_p1 = after_p1.get_data(as_text=True)
    assert "Toisen pelaajan vuoro" in html_p1
    assert "Pelitilanne: 0 - 0" in html_p1
    assert "Tasapelit: 0" in html_p1
    assert "data-arena-p1=" not in html_p1
    assert "Pelaaja 1 voitti!" not in html_p1
    assert "Pelaaja 2 voitti!" not in html_p1
    assert "Tasapeli!" not in html_p1

    # Invalid move from Player 2 keeps waiting for Player 2
    after_invalid_p2 = client.post(
        "/peli", data={"move": "bogus"}, follow_redirects=True
    )
    html_invalid = after_invalid_p2.get_data(as_text=True)
    assert "Toisen pelaajan vuoro" in html_invalid
    assert "Pelitilanne: 0 - 0" in html_invalid

    # Player 2 submits "p" -> Paperi beats Kivi -> Pelaaja 2 wins
    after_p2 = client.post("/peli", data={"move": "p"}, follow_redirects=True)
    assert after_p2.status_code == 200
    html_p2 = after_p2.get_data(as_text=True)
    assert "Ensimmäisen pelaajan vuoro" in html_p2
    assert "Pelitilanne: 0 - 1" in html_p2
    assert "Tasapelit: 0" in html_p2
    assert "Pelaaja 2 voitti!" in html_p2
    assert 'data-arena-p1="k"' in html_p2
    assert 'data-arena-p2="p"' in html_p2


def test_hot_seat_pvp_round_two_hides_pending_move_and_resolves_p1_win_and_draw(client):
    client.post("/", data={"mode": "a"})

    # Round 1: s vs p -> P1 wins
    client.post("/peli", data={"move": "s"})
    r1 = client.post("/peli", data={"move": "p"}, follow_redirects=True)
    html_r1 = r1.get_data(as_text=True)
    assert "Pelitilanne: 1 - 0" in html_r1
    assert "Pelaaja 1 voitti!" in html_r1

    # Round 2 step 1: P1 chooses "k"; arena does not reveal pending move
    r2_p1 = client.post("/peli", data={"move": "k"}, follow_redirects=True)
    html_r2_p1 = r2_p1.get_data(as_text=True)
    assert "Toisen pelaajan vuoro" in html_r2_p1
    assert "Pelitilanne: 1 - 0" in html_r2_p1
    assert "data-arena-p1=" not in html_r2_p1

    # Round 2 step 2: P2 chooses "k" -> draw
    r2_p2 = client.post("/peli", data={"move": "k"}, follow_redirects=True)
    html_r2_p2 = r2_p2.get_data(as_text=True)
    assert "Ensimmäisen pelaajan vuoro" in html_r2_p2
    assert "Pelitilanne: 1 - 0" in html_r2_p2
    assert "Tasapelit: 1" in html_r2_p2
    assert "Tasapeli!" in html_r2_p2
    assert 'data-arena-p1="k"' in html_r2_p2
    assert 'data-arena-p2="k"' in html_r2_p2


def test_recent_rounds_history_displays_completed_rounds_in_order(client):
    client.post("/", data={"mode": "b"})

    client.post("/peli", data={"move": "k"})
    response = client.post("/peli", data={"move": "k"}, follow_redirects=True)
    html = response.get_data(as_text=True)

    r1_pos = html.find('data-history-round="1"')
    r2_pos = html.find('data-history-round="2"')
    assert r1_pos != -1
    assert r2_pos != -1
    assert r1_pos < r2_pos

    history_slice = html[r1_pos:]
    assert "Kivi" in history_slice
    assert "Paperi" in history_slice
    assert "Sakset" in history_slice
    assert "Tekoäly voitti!" in history_slice
    assert "Pelaaja 1 voitti!" in history_slice


def test_multiple_clients_have_isolated_sessions_scores_pending_moves_and_history(app):
    client_one = _CsrfClient(app.test_client())
    client_two = _CsrfClient(app.test_client())

    client_one.post("/", data={"mode": "b"})
    client_one.post("/peli", data={"move": "k"})
    client_one.post("/peli", data={"move": "k"})

    client_two.post("/", data={"mode": "a"})
    c2_initial = client_two.get("/peli").get_data(as_text=True)
    assert "Pelitilanne: 0 - 0" in c2_initial
    assert "Tasapelit: 0" in c2_initial
    assert "Ensimmäisen pelaajan vuoro" in c2_initial
    assert "data-history-round=" not in c2_initial

    # Client 2 starts a PvP round (pending move)
    c2_p1 = client_two.post("/peli", data={"move": "s"}, follow_redirects=True)
    assert "Toisen pelaajan vuoro" in c2_p1.get_data(as_text=True)

    # Client 1 state is completely unaffected
    c1_html = client_one.get("/peli").get_data(as_text=True)
    assert "Tekoälyä vastaan" in c1_html
    assert "Pelitilanne: 1 - 1" in c1_html
    assert "Valitse siirtosi" in c1_html
    assert 'data-history-round="1"' in c1_html
    assert 'data-history-round="2"' in c1_html

    # Client 2 finishes PvP round -> P1 wins (Sakset vs Paperi)
    c2_done = client_two.post("/peli", data={"move": "p"}, follow_redirects=True)
    c2_html = c2_done.get_data(as_text=True)
    assert "Pelitilanne: 1 - 0" in c2_html
    assert 'data-history-round="1"' in c2_html
    assert 'data-history-round="2"' not in c2_html

    # Client 1 still retains its exact scores and history
    c1_after = client_one.get("/peli").get_data(as_text=True)
    assert "Pelitilanne: 1 - 1" in c1_after
    assert 'data-history-round="2"' in c1_after


def test_ending_game_shows_kiitos_summary_and_blocks_further_moves(client):
    client.post("/", data={"mode": "b"})
    active_page = client.post("/peli", data={"move": "k"}, follow_redirects=True)
    assert "Lopeta peli" in active_page.get_data(as_text=True)

    ended_page = client.post("/peli/lopeta", follow_redirects=True)
    assert ended_page.status_code == 200
    html = ended_page.get_data(as_text=True)
    assert "Kiitos!" in html
    assert "Pelitilanne: 0 - 1" in html
    assert "Tasapelit: 0" in html
    assert "Uusi peli" in html
    assert "Vaihda pelimuotoa" in html
    assert 'name="move"' not in html

    # Attempting to submit another move does not mutate scores or history
    after_move = client.post("/peli", data={"move": "k"}, follow_redirects=True)
    html_after = after_move.get_data(as_text=True)
    assert "Kiitos!" in html_after
    assert "Pelitilanne: 0 - 1" in html_after
    assert "Tasapelit: 0" in html_after
    assert 'data-history-round="2"' not in html_after


def test_restarting_ended_game_resets_scores_and_history_in_same_mode(client):
    client.post("/", data={"mode": "b"})
    client.post("/peli", data={"move": "k"})
    client.post("/peli/lopeta")

    restarted = client.post("/peli/uusi", follow_redirects=True)
    assert restarted.status_code == 200
    html = restarted.get_data(as_text=True)
    assert "Tekoälyä vastaan" in html
    assert "Kiitos!" not in html
    assert "Pelitilanne: 0 - 0" in html
    assert "Tasapelit: 0" in html
    assert "data-history-round=" not in html

    # Fresh KPSTekoaly instance plays "p" again on round 1
    first_round = client.post("/peli", data={"move": "k"}, follow_redirects=True)
    html_r1 = first_round.get_data(as_text=True)
    assert "Pelitilanne: 0 - 1" in html_r1
    assert 'data-arena-p2="p"' in html_r1


def test_ending_pvp_game_with_pending_move_does_not_score_incomplete_round(client):
    client.post("/", data={"mode": "a"})
    client.post("/peli", data={"move": "k"})

    ended = client.post("/peli/lopeta", follow_redirects=True)
    html = ended.get_data(as_text=True)
    assert "Kiitos!" in html
    assert "Pelitilanne: 0 - 0" in html
    assert "Tasapelit: 0" in html
    assert "data-arena-p1=" not in html


@pytest.mark.parametrize("asset", ["kivi.png", "paperi.png", "sakset.png"])
def test_hand_gesture_png_assets_are_served_and_referenced(client, asset):
    response = client.get(f"/static/images/{asset}")
    assert response.status_code == 200
    assert response.data.startswith(b"\x89PNG\r\n\x1a\n")

    client.post("/", data={"mode": "b"})
    game_html = client.get("/peli").get_data(as_text=True)
    assert f"/static/images/{asset}" in game_html


def test_web_game_ends_automatically_at_three_zero_with_draws_ignored(client):
    client.post("/", data={"mode": "c"})

    # 2 wins + 1 draw -> game remains active
    for _ in range(2):
        resp = client.post("/peli", data={"move": "p"}, follow_redirects=True)
        html = resp.get_data(as_text=True)
        assert "Kiitos!" not in html
        assert 'name="move"' in html

    draw_resp = client.post("/peli", data={"move": "k"}, follow_redirects=True)
    draw_html = draw_resp.get_data(as_text=True)
    assert "Pelitilanne: 2 - 0" in draw_html
    assert "Tasapelit: 1" in draw_html
    assert "Kiitos!" not in draw_html

    # 3rd win with a 3-win lead ends the game automatically
    final_resp = client.post("/peli", data={"move": "p"}, follow_redirects=True)
    final_html = final_resp.get_data(as_text=True)
    assert "Kiitos!" in final_html
    assert "Pelaaja 1 voitti pelin!" in final_html
    assert "Pelitilanne: 3 - 0" in final_html
    assert "Tasapelit: 1" in final_html
    assert 'name="move"' not in final_html

    # Further moves cannot alter final score
    locked_resp = client.post("/peli", data={"move": "p"}, follow_redirects=True)
    locked_html = locked_resp.get_data(as_text=True)
    assert "Pelitilanne: 3 - 0" in locked_html
    assert 'data-history-round="5"' not in locked_html


def test_web_game_requires_two_win_lead_after_three_wins(client):
    client.post("/", data={"mode": "c"})

    # KPSParempiTekoaly plays "k": "p" wins, "s" loses
    for move in ["p", "s", "p", "s"]:  # 2 - 2
        resp = client.post("/peli", data={"move": move}, follow_redirects=True)
        assert "Kiitos!" not in resp.get_data(as_text=True)

    # 3 - 2 must NOT end the game (only 1-win lead)
    three_two = client.post("/peli", data={"move": "p"}, follow_redirects=True)
    html_3_2 = three_two.get_data(as_text=True)
    assert "Pelitilanne: 3 - 2" in html_3_2
    assert "Kiitos!" not in html_3_2
    assert "Pelaaja 1 voitti pelin!" not in html_3_2
    assert 'name="move"' in html_3_2

    # 4 - 2 ends the game automatically (3+ wins and 2-win lead)
    four_two = client.post("/peli", data={"move": "p"}, follow_redirects=True)
    html_4_2 = four_two.get_data(as_text=True)
    assert "Pelitilanne: 4 - 2" in html_4_2
    assert "Kiitos!" in html_4_2
    assert "Pelaaja 1 voitti pelin!" in html_4_2
    assert 'name="move"' not in html_4_2


def test_web_game_ends_automatically_when_ai_reaches_three_zero(client):
    client.post("/", data={"mode": "b"})

    # Tekoaly cycles p, s, k -> losing moves are k, p, s
    for move in ["k", "p"]:
        resp = client.post("/peli", data={"move": move}, follow_redirects=True)
        assert "Kiitos!" not in resp.get_data(as_text=True)

    final_resp = client.post("/peli", data={"move": "s"}, follow_redirects=True)
    final_html = final_resp.get_data(as_text=True)
    assert "Kiitos!" in final_html
    assert "Tekoäly voitti pelin!" in final_html
    assert "Pelitilanne: 0 - 3" in final_html
    assert 'name="move"' not in final_html


def test_pvp_game_requires_two_win_lead_before_player_two_wins(client):
    client.post("/", data={"mode": "a"})

    # Reach 2 - 2
    for p1, p2 in [("k", "s"), ("k", "p"), ("k", "s"), ("k", "p")]:
        client.post("/peli", data={"move": p1})
        resp = client.post("/peli", data={"move": p2}, follow_redirects=True)
        assert "Kiitos!" not in resp.get_data(as_text=True)

    # 2 - 3 must stay active (1-win lead)
    client.post("/peli", data={"move": "k"})
    two_three = client.post("/peli", data={"move": "p"}, follow_redirects=True)
    html_2_3 = two_three.get_data(as_text=True)
    assert "Pelitilanne: 2 - 3" in html_2_3
    assert "Kiitos!" not in html_2_3
    assert 'name="move"' in html_2_3

    # 2 - 4 ends the game for Player 2
    client.post("/peli", data={"move": "k"})
    two_four = client.post("/peli", data={"move": "p"}, follow_redirects=True)
    html_2_4 = two_four.get_data(as_text=True)
    assert "Pelitilanne: 2 - 4" in html_2_4
    assert "Kiitos!" in html_2_4
    assert "Pelaaja 2 voitti pelin!" in html_2_4
    assert 'name="move"' not in html_2_4


def test_post_requests_require_valid_csrf_token(app):
    raw_client = app.test_client()

    # POST / without CSRF token is rejected
    assert raw_client.post("/", data={"mode": "b"}).status_code == 400

    # Fetch valid token from home page and start a game
    home_html = raw_client.get("/").get_data(as_text=True)
    token = _extract_csrf_token(home_html)

    # Wrong CSRF token is rejected
    assert (
        raw_client.post("/", data={"mode": "b", "csrf_token": "wrong-token"}).status_code
        == 400
    )

    # Valid CSRF token succeeds
    start = raw_client.post("/", data={"mode": "b", "csrf_token": token})
    assert start.status_code == 302

    # Mutating game endpoints reject missing/invalid tokens without changing state
    assert raw_client.post("/peli", data={"move": "k"}).status_code == 400
    assert (
        raw_client.post(
            "/peli", data={"move": "k", "csrf_token": "invalid"}
        ).status_code
        == 400
    )
    assert raw_client.post("/peli/lopeta").status_code == 400
    assert raw_client.post("/peli/uusi").status_code == 400

    # Game page stays unmutated and renders the explicit hidden CSRF field
    game_html = raw_client.get("/peli").get_data(as_text=True)
    assert "Pelitilanne: 0 - 0" in game_html
    assert _extract_csrf_token(game_html) == token


def test_default_app_config_uses_random_secret_and_hardened_session_cookies(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    app_one = create_app()
    app_two = create_app()

    assert app_one.config["SECRET_KEY"] != "dev-secret-key"
    assert len(app_one.config["SECRET_KEY"]) >= 32
    assert app_one.config["SECRET_KEY"] != app_two.config["SECRET_KEY"]
    assert app_one.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app_one.config["SESSION_COOKIE_SAMESITE"] == "Lax"


@pytest.mark.parametrize("endpoint", ["/peli", "/peli/lopeta", "/peli/uusi"])
def test_sessionless_post_endpoints_redirect_to_home(client, endpoint):
    response = client.post(endpoint, data={"move": "k"})

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")


