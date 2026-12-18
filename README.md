# nose zmittag experience

Tägliche Mittagsübersicht für Nose AG (Hardturmstrasse 171, Zürich-West):
**https://henrikdesign.github.io/zmittag/**

Eine Seite mit Karte und Liste: welche Lokale heute offen sind, was es gibt, wie weit es ist und was es ungefähr kostet.
Dazu das aktuelle Wetter, eine Suche (versteht Oberbegriffe wie «Fisch» oder «vegan») und ein Drehrad zum Auslosen.

## Wie es funktioniert

```
Quellen (Websites, PDF)  ->  zmittag/sources/*   ->  collect.py  ->  site.py  ->  public/index.html  ->  GitHub Pages
feste Angaben            ->  config.py, data/menus.json  ---------^
Seitenvorlage            ->  web/index.html + style.css + app.js  -^
```

- **Täglich gelesen:** Mensa Molki und Bistro Tonino (food2050), Migros Topolino (Wochen-PDF), Restaurant Viadukt,
  Westhive, Roots Kitchen, naanu, dazu der Foodtrucks-Plan der ZHdK.
- **Feste Karten:** stehen in `zmittag/data/menus.json` (von den Websites der Lokale übernommen, Stand im Infofenster).
- **Typischer Preis:** Median der Hauptgerichte; Beilagen, Snacks, Desserts und Getränke zählen nicht.
- **Wetter:** Die Seite holt das aktuelle Wetter direkt bei Open-Meteo (alle 10 Minuten). Fällt das aus,
  steht die Prognose für 11–14 Uhr aus dem Tageslauf da.
- **Strassenkarte:** aus OpenStreetMap-Daten selbst gezeichnet (`zmittag/data/map_zurich_west.txt`), ohne Kartenkacheln,
  ohne Cookies, ohne API-Schlüssel.
- Die fertige Seite ist **eine einzige HTML-Datei**. Sie lädt nur das Wetter nach.

## Zeitplan

`.github/workflows/zmittag.yml` baut die Seite
- werktags über Mittag (11:00–13:00 Zürich, erster erfolgreicher Lauf zählt),
- kurz nach Mitternacht (damit morgens schon der neue Tag steht),
- nach jeder Änderung auf `main`,
- und von Hand unter *Actions → Zmittag → Run workflow*.

Vorher laufen alle Tests. Ist keine einzige Quelle lesbar, schlägt der Lauf fehl und die alte Seite bleibt stehen
(GitHub meldet das per Mail).

## Ordner

| Pfad | Inhalt |
|---|---|
| `zmittag/config.py` | **Lokale, Öffnungszeiten, Ferien, Foodtruck-Plan, Koordinaten, Gehzeiten** – hier wird gepflegt |
| `zmittag/data/menus.json` | Speisekarten der Lokale mit fester Karte |
| `zmittag/sources/` | ein Leser pro Quelle mit Tagesmenü |
| `zmittag/collect.py` | ruft alle Leser auf; fällt einer aus, laufen die anderen weiter |
| `zmittag/site.py` | baut die Daten für die Seite (Preise, Gehzeit, Foodtrucks) und setzt die Datei zusammen |
| `zmittag/web/` | Seitenvorlage: `index.html` (Gerüst), `style.css` (Aussehen), `app.js` (Karte, Liste, Suche, Drehrad) |
| `zmittag/weather.py` | Prognose für über Mittag |
| `tests/` | Tests mit gespeicherten Originalseiten in `tests/fixtures/` |
| `preview/build.py` | Vorschau mit festen Testdaten, ohne Netz |
| `scripts/simulate.py` | echte Quellen für ein Datum lesen und die Seite bauen, ohne zu veröffentlichen |

## Häufige Anpassungen

- **Lokal hinzufügen:** in `config.py` einen `Fixed(...)`-Eintrag (Name, Gruppe, Kurzbeschreibung, Google-Place-ID,
  Öffnungszeiten, Website), dazu Koordinaten in `COORDS` und Gehweg in Metern in `WALK`. Die Speisekarte kommt
  als Eintrag mit gleichem Namen in `data/menus.json` (`source`, `as_of`, optional `from`/`note`, `sections`).
- **Ferien/Öffnungszeiten:** `Hours(..., closed=[(von, bis)])` beim Lokal.
- **Foodtrucks:** `FOODTRUCKS` (Wochentag → Trucks) in `config.py`.
- **Aussehen:** Farben und Abstände stehen als Variablen oben in `web/style.css` (`--red`, `--sub`, `--m`, `--g` …).
- **Suchbegriffe:** Liste `SYN` in `web/app.js` (z. B. welche Wörter zu «Fisch» gehören).

## Lokal ausprobieren

```
pip install -r requirements.txt
python -m pytest -q                 # Tests
python preview/build.py             # Vorschau -> preview/out/index.html
python -m zmittag --site public     # echte Seite von heute -> public/index.html
```

## Früherer Stand

- Zweig `mit-bewertung`: Stand mit Bewertungen (1–5 Punkte) und vorbereitetem Bewertungsserver.
- Zweig `vor-umbau`: Stand vor dem Aufräumen vom 18.12.2026 (mit Teams-Post).
