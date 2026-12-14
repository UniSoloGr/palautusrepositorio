from kps import KPSParempiTekoaly, KPSPelaajaVsPelaaja
from tuomari import Tuomari


class FakeIO:
    def __init__(self, inputs):
        self._inputs = list(inputs)
        self.reads = 0

    def lue_syote(self, prompt):
        self.reads += 1
        if not self._inputs:
            raise AssertionError("Game requested another move after match already ended")
        return self._inputs.pop(0)


def test_tuomari_ends_at_three_wins_with_two_win_lead():
    tuomari = Tuomari()

    # 2 - 0 has a 2-win lead, but fewer than 3 wins
    tuomari.kirjaa_siirto("k", "s")
    tuomari.kirjaa_siirto("k", "s")
    assert not tuomari.onko_peli_ohi()

    # Draws never end the game
    for _ in range(4):
        tuomari.kirjaa_siirto("k", "k")
        assert not tuomari.onko_peli_ohi()

    # 3 - 0 reaches at least 3 wins with a 2+ win lead
    tuomari.kirjaa_siirto("k", "s")
    assert tuomari.ekan_pisteet == 3
    assert tuomari.onko_peli_ohi()


def test_tuomari_ends_at_three_one():
    tuomari = Tuomari()
    tuomari.kirjaa_siirto("k", "s")  # 1 - 0
    tuomari.kirjaa_siirto("k", "p")  # 1 - 1
    tuomari.kirjaa_siirto("k", "s")  # 2 - 1
    assert not tuomari.onko_peli_ohi()

    tuomari.kirjaa_siirto("k", "s")  # 3 - 1
    assert tuomari.onko_peli_ohi()


def test_tuomari_requires_two_win_lead_when_scores_are_close():
    tuomari = Tuomari()
    # Build to 2 - 2
    for _ in range(2):
        tuomari.kirjaa_siirto("k", "s")
        tuomari.kirjaa_siirto("k", "p")
    assert not tuomari.onko_peli_ohi()

    # 3 - 2: has 3 wins, but only a 1-win lead
    tuomari.kirjaa_siirto("k", "s")
    assert not tuomari.onko_peli_ohi()

    # 3 - 3 -> 3 - 4: still only a 1-win lead
    tuomari.kirjaa_siirto("k", "p")
    assert not tuomari.onko_peli_ohi()
    tuomari.kirjaa_siirto("k", "p")
    assert not tuomari.onko_peli_ohi()

    # 3 - 5: Player 2 reaches a 2-win lead
    tuomari.kirjaa_siirto("k", "p")
    assert tuomari.tokan_pisteet == 5
    assert tuomari.onko_peli_ohi()


def test_cli_game_ends_automatically_at_three_zero_without_extra_reads(capsys):
    # KPSParempiTekoaly plays "k"; "p" wins every round.
    # Extra move confirms the loop exits immediately at 3 - 0.
    io = FakeIO(["p", "p", "p", "p"])
    game = KPSParempiTekoaly(io)

    game.pelaa()

    output = capsys.readouterr().out
    assert io.reads == 3
    assert "Kiitos!" in output
    assert "Pelitilanne: 3 - 0" in output


def test_cli_pvp_continues_at_two_three_and_ends_at_two_four(capsys):
    moves = [
        "k", "k",  # draw
        "k", "s",  # 1 - 0
        "k", "p",  # 1 - 1
        "k", "s",  # 2 - 1
        "k", "p",  # 2 - 2
        "k", "p",  # 2 - 3 -> must NOT end (only 1-win lead)
        "k", "p",  # 2 - 4 -> ends here (3+ wins and 2-win lead)
        "k", "p",  # must not be read
    ]
    io = FakeIO(moves)
    game = KPSPelaajaVsPelaaja(io)

    game.pelaa()

    output = capsys.readouterr().out
    assert io.reads == 14
    assert "Kiitos!" in output
    assert "Pelitilanne: 2 - 4" in output
    assert "Tasapelit: 1" in output
