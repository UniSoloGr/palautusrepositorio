from kps import KPSParempiTekoaly, KPSPelaajaVsPelaaja
from tuomari import Tuomari


class FakeIO:
    def __init__(self, inputs):
        self._inputs = list(inputs)
        self.reads = 0

    def lue_syote(self, prompt):
        self.reads += 1
        if not self._inputs:
            raise AssertionError("Game requested another move after reaching 5 wins")
        return self._inputs.pop(0)


def test_tuomari_marks_game_over_when_first_player_reaches_five_wins():
    tuomari = Tuomari()

    for _ in range(4):
        tuomari.kirjaa_siirto("k", "s")
        assert not tuomari.onko_peli_ohi()

    # Draws never end the game
    for _ in range(5):
        tuomari.kirjaa_siirto("k", "k")
        assert not tuomari.onko_peli_ohi()

    tuomari.kirjaa_siirto("k", "s")
    assert tuomari.ekan_pisteet == 5
    assert tuomari.onko_peli_ohi()


def test_tuomari_marks_game_over_when_second_player_reaches_five_wins():
    tuomari = Tuomari()

    for _ in range(4):
        tuomari.kirjaa_siirto("k", "p")
        assert not tuomari.onko_peli_ohi()

    tuomari.kirjaa_siirto("k", "p")
    assert tuomari.tokan_pisteet == 5
    assert tuomari.onko_peli_ohi()


def test_cli_game_ends_automatically_when_player_one_reaches_five_wins(capsys):
    # KPSParempiTekoaly plays "k"; "p" wins every round.
    # Provide an extra 6th move to confirm the loop stops at 5 wins.
    io = FakeIO(["p", "p", "p", "p", "p", "p"])
    game = KPSParempiTekoaly(io)

    game.pelaa()

    output = capsys.readouterr().out
    assert io.reads == 5
    assert "Kiitos!" in output
    assert "Pelitilanne: 5 - 0" in output


def test_cli_pvp_game_ends_automatically_when_player_two_reaches_five_wins(capsys):
    # 1 draw followed by 5 wins for Player 2, plus extra moves that must not be read.
    moves = [
        "k", "k",  # draw
        "k", "p",  # 0 - 1
        "k", "p",  # 0 - 2
        "k", "p",  # 0 - 3
        "k", "p",  # 0 - 4
        "k", "p",  # 0 - 5 -> ends here
        "k", "p",  # should not be read
    ]
    io = FakeIO(moves)
    game = KPSPelaajaVsPelaaja(io)

    game.pelaa()

    output = capsys.readouterr().out
    assert io.reads == 12
    assert "Kiitos!" in output
    assert "Pelitilanne: 0 - 5" in output
    assert "Tasapelit: 1" in output
