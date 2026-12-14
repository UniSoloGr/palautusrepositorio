from tuomari import Tuomari
from abc import ABC, abstractmethod
from tekoaly import Tekoaly
from tekoaly_parannettu import TekoalyParannettu
from user_input import IO

class KiviPaperiSakset(ABC):
    def __init__(self, io: IO):
        self._io = io

    def pelaa(self):
        tuomari = Tuomari()

        ekan_siirto = self._ensimmaisen_siirto()
        tokan_siirto = self._toisen_siirto(ekan_siirto)

        while self._onko_ok_siirto(ekan_siirto) and self._onko_ok_siirto(tokan_siirto):
            tuomari.kirjaa_siirto(ekan_siirto, tokan_siirto)
            print(tuomari)
            if tuomari.onko_peli_ohi():
                break
            ekan_siirto = self._ensimmaisen_siirto()
            tokan_siirto = self._toisen_siirto(ekan_siirto)

        print("Kiitos!")
        print(tuomari)

    def _ensimmaisen_siirto(self):
        return self._io.lue_syote("Ensimmäisen pelaajan siirto: ")

    @abstractmethod
    def _toisen_siirto(self, ensimmaisen_siirto):
        pass

    def _onko_ok_siirto(self, siirto):
        return siirto == "k" or siirto == "p" or siirto == "s"

class KPSPelaajaVsPelaaja(KiviPaperiSakset):
    def __init__(self, io: IO):
        super().__init__(io)

    def _toisen_siirto(self, ensimmaisen_siirto):
        return self._io.lue_syote("Toisen pelaajan siirto: ")


class KPSTekoaly(KiviPaperiSakset):
    def __init__(self, io: IO):
        super().__init__(io)
        self._tekoaly = Tekoaly()

    def _toisen_siirto(self, ensimmaisen_siirto):
        return self._tekoaly.anna_siirto()


class KPSParempiTekoaly(KiviPaperiSakset):
    def __init__(self, io: IO):
        super().__init__(io)
        self._tekoaly = TekoalyParannettu(10)

    def _toisen_siirto(self, ensimmaisen_siirto):
        return self._tekoaly.anna_siirto()