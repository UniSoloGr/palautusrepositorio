from kps import KPSPelaajaVsPelaaja, KPSTekoaly, KPSParempiTekoaly
from user_input import IO


def main():
    pelit = {
        "a": KPSPelaajaVsPelaaja(IO()),
        "b": KPSTekoaly(IO()),
        "c": KPSParempiTekoaly(IO()),
    }
    while True:
        print("Valitse pelataanko"
              "\n (a) Ihmistä vastaan"
              "\n (b) Tekoälyä vastaan"
              "\n (c) Parannettua tekoälyä vastaan"
              "\nMuilla valinnoilla lopetetaan"
              )

        vastaus = input()

        print(
            "Peli loppuu kun pelaaja antaa virheellisen siirron eli jonkun muun kuin k, p tai s"
        )

        vastaus = vastaus.strip()

        if vastaus in pelit:
            pelit[vastaus].pelaa()
        else:
            break


if __name__ == "__main__":
    main()
