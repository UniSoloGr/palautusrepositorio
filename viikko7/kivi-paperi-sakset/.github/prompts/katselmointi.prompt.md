---
description: 'Katselmoi koko projektin koodi suunnitteluperiaatteiden, testien laadun ja tietoturvan näkökulmasta'
agent: 'agent'
---

# Koodikatselmointi

Suorita perusteellinen koodikatselmointi koko projektille ja raportoi löydökset jäsennellysti suomeksi.

## Pakollinen työskentelytapa

1. **Koko projekti, ei pelkkä git diff:** Katselmoinnin on kohdistuttava koko projektiin. Älä rajaa tarkastelua `git diff`-näkymään, viimeisimpiin commiteihin tai vain osaan tiedostoista.
2. **Täydellinen tiedostoluettelo ensin:** Muodosta aivan aluksi luettelo projektin kaikista lähdekoodi-, template-, tyyli-, skripti-, konfiguraatio- ja testitiedostoista (pois lukien `.venv/`, `__pycache__/` ja generoidut raporttitiedostot). Lue ja käy jokainen luettelon tiedosto läpi kokonaisuudessaan ennen raportin kirjoittamista.
3. **Ei delegointia:** Tee katselmointi kokonaan itse. Älä delegoi katselmointia tai tiedostojen lukemista aliagentille.
4. **Vain luku:** Älä muokkaa, luo tai poista yhtäkään tiedostoa katselmoinnin aikana.

## Tarkasteltavat näkökulmat

Käsittele jokainen alla oleva näkökulma omassa osiossaan:

1. **Suunnitteluperiaatteet (Ohjelmistotuotanto, osa 4)**
   - Toisteisuus (DRY): onko koodissa, templateissa tai testeissä tarpeetonta kopioitua logiikkaa tai rakennetta?
   - Turhat ja liian tiukat riippuvuudet: onko moduulien välillä tarpeettomia riippuvuuksia, sisäisten (alaviivalla alkavien) metodien kutsuja, riippuvuuksien injektoinnin puutteita tai yhden vastuun periaatteen rikkomuksia?
   - Koodin selkeys, nimeäminen ja vastuunjako.
2. **Testien kattavuus ja laatu**
   - Kattavatko yksikkö-, integraatio- ja E2E-testit keskeisen toiminnallisuuden, virhetilanteet ja rajatapaukset?
   - Ovatko testit riippumattomia toteutuksen sisäisistä yksityiskohdista, luettavia ja toistettavia (ei ajoitusvirheitä tai jaettua tilaa)?
   - Puuttuuko testauksesta olennaisia polkuja tai komponentteja?
3. **Tietoturva**
   - Onko sovellus käynnistetty tai konfiguroitu `debug=True`-asetuksella?
   - Onko koodissa kovakoodattuja salaisuuksia (esim. `SECRET_KEY`)?
   - Validoidaanko kaikki käyttäjän syötteet palvelinpuolella?
   - Onko istuntojen hallinta, CSRF-suojaus, evästeasetukset ja mahdolliset resurssienhallintaongelmat (esim. rajattomasti kasvava muistitallennus) kunnossa?

## Raportin muoto

- Esitä jokainen kolmesta näkökulmasta omana otsikoituna osionaan.
- Jos jostain näkökulmasta ei löydy huomautettavaa, kerro se selkeästi perusteluineen.
- Ilmoita jokaisesta löydöksestä:
  - **Tiedosto ja rivinumerot** (esim. `src/web.py:106`)
  - **Kuvaus ongelmasta** ja sen merkityksestä
  - **Konkreettinen korjausehdotus**
- Päätä raportti osioon **Läpikäydyt tiedostot**, jossa luetellaan jokainen katselmoinnissa läpikäyty tiedosto.
