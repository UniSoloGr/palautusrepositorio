import pytest

from web import create_app


@pytest.fixture
def client():
    app = create_app({"TESTING": True, "SECRET_KEY": "test-secret"})
    with app.test_client() as client:
        yield client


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


