"""Vorschau der Seite mit festen Testdaten (Donnerstag, 17.12.2026), ohne Netz.

    python preview/build.py              schreibt preview/out/index.html
    python preview/build.py --wednesday  dasselbe, aber mit El Turpial unter den Foodtrucks (Konfetti testen)

In der Vorschau steht die Uhr fest auf 12:10, und die Seite lädt nichts nach (kein Live-Wetter).
Bilder zeigen auf preview/img/, weil Vorschauen in claude.ai keine fremden Bilder laden dürfen.
"""
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import conftest as c  # noqa: E402
from zmittag import site, weather  # noqa: E402
from zmittag.collect import collect  # noqa: E402

IMG = {  # Teil der Bild-URL -> lokale Datei
    "cmxg9bckf03uv": "kaesegnocchi", "cmxg9bdjt19sm": "mafe", "cmxg9bew803vq": "rahmschnitzel",
    "cmxiu0i3i01nz": "casarecce", "cmxiu042r0ymc": "maccheroncelli", "a7ec161c": "gnocchi",
    "cmxiu0oht0ynl": "pinsa",
}
PAGES = {
    "mensa-molki/menu/day": c.rsc_html("37:I[1]\n" + c.fixture_text("molki_day_2026-12-17.rsc")),
    "mensa-molki/menu/week": c.rsc_html(c.fixture_text("molki_week_51_trimmed.rsc")),
    "bistro-tonino/menu/day": c.rsc_html(c.fixture_text("tonino_day_2026-12-17.rsc")),
    "topolino/info-menueplan": c.TOPOLINO_PAGE_HTML,
    "restaurant-viadukt.ch/mittag": (ROOT / "tests/fixtures/viadukt_mittag_kw51.html").read_text(encoding="utf-8"),
    "westhive-kitchen-zuerich-hardturm": (ROOT / "tests/fixtures/westhive_hardturm_2026-12-17.html").read_text(encoding="utf-8"),
    "rootsandfriends.com": (ROOT / "tests/fixtures/roots_kitchen_2026-12-18.html").read_text(encoding="utf-8"),
    "naanu.ch": (ROOT / "tests/fixtures/naanu_home_2026-12-18.html").read_text(encoding="utf-8"),
}
PDF = c.make_topolino_pdf(json.loads((ROOT / "tests/fixtures/topolino_kw51_runs.json").read_text()))
# Wetter 17.12.2026, 11–14 Uhr (Open-Meteo): bedeckt, 3.9–6.1 °C, 0 % Regen
WX = weather.summarize({"hourly": {
    "time": ["2026-12-17T11:00", "2026-12-17T12:00", "2026-12-17T13:00", "2026-12-17T14:00"],
    "temperature_2m": [3.9, 5.4, 5.5, 6.1], "precipitation_probability": [0, 0, 0, 0],
    "precipitation": [0, 0, 0, 0], "weather_code": [3, 3, 3, 3]}})


def get_text(u):
    for k, v in PAGES.items():
        if k in u:
            return v
    raise IOError(u)


def get_bytes(u):
    if "herdern" in u:
        return PDF
    raise IOError(u)


def local_img(u):
    if not u:
        return None
    return next((f"img/{f}.jpg" for k, f in IMG.items() if k in u), u)


def main(argv):
    days = collect(c.THU, get_text, get_bytes)
    data = site.build_data(days, c.THU, image=local_img, weather=WX)
    data["preview"] = True
    if "--wednesday" in argv:   # Wesley's Kitchen gegen El Turpial tauschen
        for p in data["places"]:
            if p["id"] == "truck-wesley-s-kitchen":
                p.update(id="truck-el-turpial", name="El Turpial", short="El Turpial", hint="Arepas",
                         web="https://www.elturpial.ch/", dishes=[], typPrice=None, priceMin=None, priceMax=None)
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    shutil.copytree(HERE / "img", out / "img", dirs_exist_ok=True)
    (out / "index.html").write_text(site.render(data), encoding="utf-8")
    print(out / "index.html")


if __name__ == "__main__":
    main(sys.argv[1:])
