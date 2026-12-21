"""Erzeugt die Tagesseite: eine einzige HTML-Datei mit eingebetteten Daten, Stil und Logik.

Quellen der Seite liegen in zmittag/web/ (index.html, style.css, app.js) und werden hier zusammengesetzt.
python -m zmittag --site public/   schreibt public/index.html (für GitHub Pages)
"""
from __future__ import annotations

import json
import re
import statistics
import math
import os
import unicodedata
from datetime import date
from pathlib import Path
from typing import Callable, Optional

from .fmt import chf, de_date
from .config import FOODTRUCK_FOOD, FOODTRUCK_URLS, maps_url, COORDS, FIXED, GROUPS, HOURS, OFFICE_LATLNG, VENUE_BY_ID, WALK
from .models import Dish, VenueDay

HERE = Path(__file__).resolve().parent
WEB = HERE / "web"   # index.html, style.css, app.js
MAP_DATA = HERE / "data" / "map_zurich_west.txt"


def walk(key: str, lat: float, lng: float) -> tuple[int, Optional[int]]:
    """Gehzeit (Min.) und Weglänge (m) aus der Routenberechnung; Rückfall: Luftlinie-Schätzung."""
    if key in WALK:
        return WALK[key]
    return walk_minutes(lat, lng), None


def walk_minutes(lat: float, lng: float) -> int:
    """Grobe Gehzeit: Luftlinie × 1.3 (Umwege) bei 80 m/min – nur Rückfall."""
    la0, lo0 = OFFICE_LATLNG
    dy = (lat - la0) * 111_320
    dx = (lng - lo0) * 111_320 * math.cos(math.radians(la0))
    return max(1, round(math.hypot(dx, dy) * 1.3 / 80))


def _dish(x: Dish, image: Callable[[Optional[str]], Optional[str]]) -> dict:
    return {
        "name": x.name, "line": x.line, "desc": x.description, "incl": x.included,
        "price": chf(x), "img": image(x.image_url), "vegan": bool(x.vegan),
        "veg": bool(x.vegetarian or x.vegan), "climate": x.climate == "LOW", "origin": x.origin,
        "soup": x.is_soup,
    }


def _price_stats(prices: list[float]) -> dict:
    """Typischer Preis = Median der Hauptgerichte (bei gerader Anzahl der tiefere der beiden mittleren,
    damit es ein echter Preis von der Karte ist), dazu die Spanne für das Popup."""
    p = sorted(x for x in prices if x)
    if not p:
        return {"typPrice": None, "priceMin": None, "priceMax": None}
    return {"typPrice": statistics.median_low(p), "priceMin": p[0], "priceMax": p[-1]}


def _daily_prices(dishes: list[Dish]) -> list[float]:
    return [x.price_chf for x in dishes if x.price_chf and not x.is_soup and x.price_note != "pro 100 g"]


MENUS_FILE = Path(__file__).parent / "data" / "menus.json"


# Abschnitte, die keine Hauptgerichte sind (am Anfang des Abschnittsnamens; «Lunch-Menüs (mit Getränk)» zählt also)
SIDE_RE = re.compile(r"^\s*(beilage|sides?\b|extra|hinweis|vorspeise|starter|naan|dessert|getränk|drinks?\b|nachos|snack|chips|apéro|apero)", re.I)
LUNCH_RE = re.compile(r"mittag|lunch", re.I)


def _fixed_prices(md: list[dict]) -> list[float]:
    """Preise der Hauptgerichte; gibt es Mittagsabschnitte, zählen nur diese."""
    mains = [x for x in md if x["p"] and not SIDE_RE.search(x["line"])]
    lunch = [x for x in mains if LUNCH_RE.search(x["line"])]
    return [x["p"] for x in (lunch or mains)]


def load_menus() -> dict:
    """Feste Speisekarten (von den Websites der Lokale abgeschrieben, mit Quelle und Stand)."""
    try:
        return json.loads(MENUS_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def _menu_dishes(m: dict) -> list[dict]:
    out = []
    for sec, items in m.get("sections", []):
        for name, desc, price, tag in items:
            out.append({"name": name, "line": sec, "desc": desc, "incl": "",
                        "price": f"{price:.2f}" if price else "", "img": None,
                        "vegan": tag == "vegan", "veg": tag in ("veg", "vegan"),
                        "climate": False, "origin": "", "soup": False, "p": price})
    return out


def truck_id(name: str) -> str:
    """Gleiche ID wie im Browser (truckId), damit Bewertungen am Truck hängen, nicht am Wochentag."""
    base = unicodedata.normalize("NFD", name.split(" (")[0].lower())
    return "truck-" + re.sub(r"[^a-z0-9]+", "-", base).strip("-")


def _split_trucks(places: list[dict]) -> list[dict]:
    """Jeder Foodtruck wird ein eigener Eintrag (eigener Pin, eigene Bewertung).
    Ohne Trucks (z. B. Semesterferien) bleibt der Sammeleintrag mit Status stehen."""
    out, menus = [], load_menus()
    for p in places:
        if p["id"] != "foodtrucks" or not p["dishes"]:
            out.append(p)
            continue
        for i, d in enumerate(p["dishes"]):
            m = re.match(r"(.+?)\s*\((.+)\)\s*$", d["name"])
            name, hint = (m.group(1), m.group(2)) if m else (d["name"], "")
            hint = FOODTRUCK_FOOD.get(name, hint)
            out.append({**p, "id": truck_id(d["name"]), "name": name, "short": name, "hint": hint,
                        "group": "Foodtruck vor dem Toni-Areal",
                        # gleicher Standort; die Karte stapelt die Pins untereinander
                        "dishes": [], "note": "",
                        # eigene Website des Trucks (von der ZHdK-Seite verlinkt), sonst Google-Maps-Suche
                        "web": FOODTRUCK_URLS.get(name) or maps_url(name + " Foodtruck", None),
                        "webMaps": name not in FOODTRUCK_URLS})
            m = menus.get(name)
            if m:   # Karte des Trucks (von seiner Website), für Popup und typischen Preis
                md = _menu_dishes(m)
                out[-1].update({"dishes": md, **_price_stats(_fixed_prices(md)), "source": m.get("source", ""),
                                "menuNote": m.get("note", ""), "menuAsOf": m.get("as_of", ""), "menuFrom": m.get("from", "")})
    return out


def build_data(days: list[VenueDay], d: date,
               image: Callable[[Optional[str]], Optional[str]] = lambda u: u,
               weather: Optional[dict] = None) -> dict:
    places = []
    for vd in days:
        v = VENUE_BY_ID[vd.venue_id]
        lat, lng = COORDS[vd.venue_id]
        soft = vd.venue_id in ("markthalle", "quartier5", "bigben")   # Lokal hat auch ohne lesbare Mittagskarte offen (à la carte)
        places.append({
            "id": vd.venue_id, "name": v.name, "short": v.short, "emoji": v.emoji,
            "kind": "trucks" if vd.venue_id == "foodtrucks" else "daily",
            "lat": lat, "lng": lng, "walk": walk(vd.venue_id, lat, lng)[0], "meters": walk(vd.venue_id, lat, lng)[1],
            "open": bool(vd.open and (vd.ok or soft)), "hours": vd.hours,
            "status": ("" if vd.ok or soft else "Menü konnte heute nicht gelesen werden.")
                      or ("" if vd.open else (vd.note if vd.note.startswith("Heute") else "Heute geschlossen.")),
            "note": vd.note if vd.venue_id in ("topolino", "viadukt", "westhive", "naanu", "roots", "markthalle", "quartier5", "bigben") else "",
            "source": vd.source_url, "route": v.route if (v.place_id or v.address) else None,
            "dishes": [_dish(x, image) for x in vd.dishes] if vd.ok else [],
            **_price_stats(_daily_prices(vd.dishes) if vd.ok and vd.open else []),
            "seats": vd.venue_id != "foodtrucks",
            "web": v.url or maps_url(v.name, v.place_id), "webMaps": not v.url,
        })
    places = _split_trucks(places)
    menus = load_menus()
    for f in FIXED:
        lat, lng = COORDS[f.name]
        h = f.hours.for_day(d)
        m = menus.get(f.name) or {}
        md = _menu_dishes(m)
        prices = _fixed_prices(md)
        places.append({
            "id": "fx-" + f.name.lower().replace(" ", "-").replace("'", "").replace(".", ""),
            "name": f.name, "short": f.name, "emoji": "",
            "kind": "fixed", "group": GROUPS[f.group], "hint": f.hint,
            "lat": lat, "lng": lng, "walk": walk(f.name, lat, lng)[0], "meters": walk(f.name, lat, lng)[1],
            "open": h is not None, "hours": f"{h[0]:%H:%M}–{h[1]:%H:%M}" if h else "",
            "status": "" if h else "Heute geschlossen.", "route": f.route, "dishes": md,
            **_price_stats(prices), "seats": f.seats, "changing": f.changing,
            "source": m.get("source") or f.url, "menuNote": m.get("note", ""), "menuAsOf": m.get("as_of", ""), "menuFrom": m.get("from", ""),
            "web": f.url or maps_url(f.name, f.place_id), "webMaps": not f.url,
        })
    return {
        "date": d.isoformat(), "dateLabel": de_date(d),
        # wer die Seite gebaut hat: "schedule" (täglicher Lauf) oder "manual" – der Zeitplan prüft das
        "run": os.environ.get("ZMITTAG_RUN", "manual"),
        "office": {"lat": OFFICE_LATLNG[0], "lng": OFFICE_LATLNG[1], "label": "Nose"},
        "places": places, "weather": weather,
    }


def render(data: dict, map_data: Optional[dict] = None) -> str:
    if map_data is None and MAP_DATA.exists():
        lines = [ln for ln in MAP_DATA.read_text(encoding="utf-8").splitlines() if ln and not ln.startswith("#")]
        map_data = {"enc": "\n".join(lines), "credit": "© OpenStreetMap-Mitwirkende"}
    blob = json.dumps({"day": data, "map": map_data or {}}, ensure_ascii=False, separators=(",", ":"))
    blob = blob.replace("<", "\\u003c")  # jedes < maskieren: sicher in <script> einbetten
    page = (WEB / "index.html").read_text(encoding="utf-8")
    # Reihenfolge wichtig: Daten zuletzt, damit Text aus den Menüs nie als Platzhalter gelesen wird
    page = page.replace("/*ZMITTAG_CSS*/", (WEB / "style.css").read_text(encoding="utf-8"))
    page = page.replace("/*ZMITTAG_JS*/", (WEB / "app.js").read_text(encoding="utf-8"))
    return page.replace("/*ZMITTAG_DATA*/null", blob)


def write(days: list[VenueDay], d: date, out_dir: str | Path, weather: Optional[dict] = None) -> Path:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    p = out / "index.html"
    p.write_text(render(build_data(days, d, weather=weather)), encoding="utf-8")
    return p
