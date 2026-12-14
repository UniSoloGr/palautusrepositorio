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
