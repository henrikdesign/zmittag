"""Drei Darstellungen der Tagesübersicht als Teams Adaptive Cards (Schema 1.4).

A  kompakt   – Liste pro Lokal mit kleinem Foto, Preis rechts. Schnell scannbar, auch mobil.
B  schaufenster – Pro Lokal ein grosses Foto des Hauptgerichts, Rest als Kurzliste.
C  lust      – Nach Art gruppiert (Vegi, Fleisch & Fisch, Pasta, Suppe) über alle Lokale.

Alle Karten: nur Action.OpenUrl (von Teams-Workflows unterstützt), keine Eingaben.
"""
from __future__ import annotations

from datetime import date
from typing import Optional

from .config import FIXED, GROUPS as FIXED_GROUPS, VENUE_BY_ID, WALK
from .models import Dish, VenueDay

WD = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
MO = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
      "September", "Oktober", "November", "Dezember"]
SCHEMA = "http://adaptivecards.io/schemas/adaptive-card.json"
MAX_BYTES = 28_000  # Teams-Limit für Nachrichten ~28 KB


def de_date(d: date) -> str:
    return f"{WD[d.weekday()]}, {d.day}. {MO[d.month - 1]}"


def chf(x: Dish) -> str:
    if x.price_chf is None:
        return ""
    s = f"{x.price_chf:.2f}"
    return f"{s} / 100 g" if x.price_note == "pro 100 g" else s


def tags(x: Dish) -> str:
    t = []
    if x.vegan:
        t.append("vegan")
    elif x.vegetarian:
        t.append("vegi")
    if x.climate == "LOW":
        t.append("klimafreundlich")
    return " · ".join(t)


def _txt(text: str, **kw) -> dict:
    d = {"type": "TextBlock", "text": text, "wrap": True}
    d.update(kw)
    return d


def _venue_title(vd: VenueDay) -> str:
    v = VENUE_BY_ID[vd.venue_id]
    extra = f" · {vd.hours}" if vd.hours and vd.open and vd.ok else ""
    mins = v.walk_min or (WALK.get(vd.venue_id) or (None,))[0]
    walk = f" · {mins} Min. zu Fuss" if mins else ""
    route = f" · [Route]({v.route})" if v.place_id else ""
    return f"**{v.name}**{extra}{walk}{route}"


def _status_block(vd: VenueDay) -> Optional[dict]:
    if not vd.ok:
        return _txt(f"Menü konnte heute nicht gelesen werden – [Original ansehen]({vd.source_url})",
                    isSubtle=True, size="Small", spacing="Small")
    if not vd.open:
        return _txt(vd.note if vd.note.startswith("Heute") else "Heute geschlossen.",
                    isSubtle=True, size="Small", spacing="Small")
    return None


def _main_dishes(vd: VenueDay) -> list[Dish]:
    return [x for x in vd.dishes if not x.is_soup]


def _soup(vd: VenueDay) -> Optional[Dish]:
    return next((x for x in vd.dishes if x.is_soup), None)


def _card(body: list, actions: list, summary: str) -> dict:
    return {
        "$schema": SCHEMA, "type": "AdaptiveCard", "version": "1.4",
        "msteams": {"width": "Full"},
        "fallbackText": summary,
        "body": body, "actions": actions,
    }


import os


def _weather_blocks(wx: Optional[dict]) -> list:
    if not wx:
        return []
    t = f"{wx['tmax']}°" if wx["tmin"] == wx["tmax"] else f"{wx['tmin']}–{wx['tmax']}°"
    out = [_txt(f"Wetter: {t} · {wx['text']} über Mittag", size="Small", spacing="Small")]
    if wx.get("warn"):
        out.append(_txt(f"{wx['warn']}", size="Small", color="Attention", weight="Bolder", spacing="None"))
    return out


def _header(d: date, subtitle: str) -> list:
    # Wortmarke im Stil des Nose-Logos: "nose" rot (Teams-Farbe Attention), Rest hell und leicht
    return [
        {"type": "ColumnSet", "spacing": "None", "columns": [
            {"type": "Column", "width": "auto", "items": [
                _txt("nose", size="ExtraLarge", weight="Bolder", color="Attention", spacing="None")]},
            {"type": "Column", "width": "stretch", "spacing": "Small", "items": [
                _txt("zmittag", size="ExtraLarge", weight="Lighter", isSubtle=True, spacing="None")]},
        ]},
        _txt(de_date(d), size="Large", weight="Lighter", spacing="Small"),
        _txt(subtitle, isSubtle=True, spacing="None", size="Small"),
    ]


def _actions(days: list[VenueDay]) -> list:
    acts = []
    site_url = os.environ.get("ZMITTAG_SITE_URL", "").strip()
    if site_url.startswith("https://"):
        acts.append({"type": "Action.OpenUrl", "title": "Karte", "url": site_url})
    for vd in days:
        if vd.venue_id == "foodtrucks" or not vd.source_url:
            continue
        acts.append({"type": "Action.OpenUrl", "title": VENUE_BY_ID[vd.venue_id].short,
                     "url": vd.source_url})
    return acts


def fixed_block(d: date) -> Optional[dict]:
    """Lokale mit fester Karte, heute offen, nach Küche gruppiert, jeder Name = Fussroute."""
    rows = []
    for key, title in FIXED_GROUPS.items():
        items = [f for f in FIXED if f.group == key and f.hours.for_day(d)]
        if items:
            links = " · ".join(f"[{f.name}]({f.route})" for f in items)
            rows.append(_txt(f"**{title}:** {links}", size="Small", spacing="Small"))
    if not rows:
        return None
    return {"type": "Container", "spacing": "Medium", "separator": True, "items": [
        _txt("**Immer da** – feste Karte, heute offen (Name antippen = Fussweg ab Nose)",
             spacing="None"), *rows]}


def _footer() -> dict:
    return _txt("Preise für Externe (CHF). Angaben ohne Gewähr – massgebend ist das Angebot vor Ort.",
                isSubtle=True, size="Small", spacing="Medium", separator=True)


def summary(days: list[VenueDay]) -> str:
    parts = []
    for vd in days:
        if vd.venue_id == "foodtrucks":
            continue
        m = _main_dishes(vd)
        if vd.ok and vd.open and m:
            parts.append(f"{VENUE_BY_ID[vd.venue_id].short}: {m[0].name}")
    return "Zmittag – " + (", ".join(parts) if parts else "heute kein Menü gefunden")


def _foodtruck_line(vd: VenueDay) -> Optional[dict]:
    if not vd.open or not vd.dishes:
        return None
    names = ", ".join(x.name for x in vd.dishes)
    return _txt(f"{_venue_title(vd)}\n\n{names}", spacing="Medium", separator=True)


# ======================================================================= A: kompakt
def _dish_row(x: Dish, thumb: bool = True) -> dict:
    left = []
    if thumb:
        left = [{
            "type": "Column", "width": "48px", "verticalContentAlignment": "Center",
            "items": [{"type": "Image", "url": x.image_url, "width": "44px", "altText": x.name}]
            if x.image_url else [_txt("–", horizontalAlignment="Center")],
        }]
    lines = [_txt(f"**{x.name}**", spacing="None")]
    sub = " · ".join(s for s in [x.description, x.included] if s)
    if sub:
        lines.append(_txt(sub, isSubtle=True, size="Small", spacing="None"))
    tg = tags(x)
    if tg:
        lines.append(_txt(tg, size="Small", color="Good", spacing="None"))
    return {
        "type": "ColumnSet", "spacing": "Small",
        "columns": left + [
            {"type": "Column", "width": "stretch", "items": lines},
            {"type": "Column", "width": "auto", "verticalContentAlignment": "Center",
             "items": [_txt(chf(x), weight="Bolder", horizontalAlignment="Right")]},
        ],
    }


def card_kompakt(days: list[VenueDay], weather: Optional[dict] = None) -> dict:
    d = days[0].day
    body = _header(d, "Was es heute rund ums Toni-Areal gibt") + _weather_blocks(weather)
    for vd in days:
        if vd.venue_id in ("foodtrucks", "naanu", "roots"):   # naanu: Platz im 28-KB-Limit; steht auf der Website
            continue
        c = {"type": "Container", "spacing": "Medium", "separator": True,
             "items": [_txt(_venue_title(vd), spacing="None")]}
        st = _status_block(vd)
        if st:
            c["items"].append(st)
        else:
            for x in _main_dishes(vd):
                c["items"].append(_dish_row(x))
            s = _soup(vd)
            if s:
                c["items"].append(_txt(f"Suppe: {s.name} · {chf(s)}", size="Small", isSubtle=True))
            if vd.note and vd.venue_id == "topolino":
                c["items"].append(_txt(vd.note, size="Small", isSubtle=True, spacing="None"))
        body.append(c)
    ft = _foodtruck_line(next((v for v in days if v.venue_id == "foodtrucks"), None) or VenueDay("foodtrucks", "", d, open=False))
    if ft:
        body.append(ft)
    fb = fixed_block(d)
    if fb:
        body.append(fb)
    body.append(_footer())
    return _card(body, _actions(days), summary(days))


# ======================================================================= B: schaufenster
def _hero(vd: VenueDay) -> Optional[Dish]:
    mains = _main_dishes(vd)
    with_img = [x for x in mains if x.image_url]
    # Bevorzugt das günstigste Menü mit Foto, das kein Gewichtspreis ist
    regular = [x for x in with_img if x.price_note != "pro 100 g"]
    pool = regular or with_img
    return min(pool, key=lambda x: x.price_chf or 99) if pool else (mains[0] if mains else None)


def card_schaufenster(days: list[VenueDay], weather: Optional[dict] = None) -> dict:
    d = days[0].day
    body = _header(d, "Je ein Teller pro Lokal – darunter die weiteren Menüs") + _weather_blocks(weather)
    for vd in days:
        if vd.venue_id == "foodtrucks":
            continue
        c = {"type": "Container", "spacing": "Large", "separator": True,
             "items": [_txt(_venue_title(vd), spacing="None", size="Medium")]}
        st = _status_block(vd)
        if st:
            c["items"].append(st)
            body.append(c)
            continue
        h = _hero(vd)
        if h and h.image_url:
            # feste Höhe statt volle Breite: sonst wird der Post im Kanal sehr lang
            c["items"].append({"type": "Image", "url": h.image_url, "height": "180px",
                               "horizontalAlignment": "Center", "altText": h.name, "spacing": "Small"})
        if h:
            c["items"].append({
                "type": "ColumnSet", "spacing": "Small", "columns": [
                    {"type": "Column", "width": "stretch", "items": [
                        _txt(f"**{h.name}**", size="Medium", spacing="None"),
                        *([_txt(" · ".join(s for s in [h.description, h.included] if s), isSubtle=True, spacing="None")]
                          if (h.description or h.included) else []),
                        *([_txt(tags(h), size="Small", color="Good", spacing="None")] if tags(h) else []),
                    ]},
                    {"type": "Column", "width": "auto", "items": [
                        _txt(f"CHF {chf(h)}", weight="Bolder", size="Medium")]},
                ]})
        others = [x for x in vd.dishes if x is not h]
        for x in others:
            c["items"].append({"type": "ColumnSet", "spacing": "None", "columns": [
                {"type": "Column", "width": "stretch", "items": [
                    _txt(("Suppe: " if x.is_soup else "") + x.name + (f" · {tags(x)}" if tags(x) else ""),
                         size="Small", spacing="None")]},
                {"type": "Column", "width": "auto", "items": [
                    _txt(chf(x) or "–", size="Small", spacing="None", horizontalAlignment="Right")]},
            ]})
        if vd.note and vd.venue_id == "topolino":
            c["items"].append(_txt(vd.note, size="Small", isSubtle=True, spacing="Small"))
        body.append(c)
    ft = _foodtruck_line(next((v for v in days if v.venue_id == "foodtrucks"), None) or VenueDay("foodtrucks", "", d, open=False))
    if ft:
        body.append(ft)
    fb = fixed_block(d)
    if fb:
        body.append(fb)
    body.append(_footer())
    return _card(body, _actions(days), summary(days))


# ======================================================================= C: lust
GROUPS = [
    ("veg", "Vegi & vegan"),
    ("pasta", "Pasta & Pinsa"),
    ("meat", "Fleisch & Fisch"),
    ("other", "Weitere Menüs"),
    ("soup", "Suppen"),
]


def group_of(x: Dish) -> str:
    if x.is_soup:
        return "soup"
    ln = x.line.lower()
    if "pasta" in ln or "pinsa" in ln or "casa" in ln:
        return "pasta"
    if x.vegetarian or x.vegan or x.has_meat is False:
        return "veg"
    return "meat" if x.has_meat else "other"


def card_lust(days: list[VenueDay], weather: Optional[dict] = None) -> dict:
    d = days[0].day
    body = _header(d, "Alle Lokale nach Art sortiert – such dir aus, worauf du Lust hast") + _weather_blocks(weather)
    pics = [x for vd in days if vd.ok and vd.open for x in _main_dishes(vd) if x.image_url and x.price_note != "pro 100 g"][:4]
    if pics:
        body.append({"type": "ImageSet", "imageSize": "Medium", "spacing": "Medium",
                     "images": [{"type": "Image", "url": x.image_url, "altText": x.name} for x in pics]})
    buckets: dict[str, list[tuple[Dish, VenueDay]]] = {g: [] for g, _ in GROUPS}
    for vd in days:
        if vd.venue_id == "foodtrucks" or not (vd.ok and vd.open):
            continue
        for x in vd.dishes:
            buckets[group_of(x)].append((x, vd))
    for g, title in GROUPS:
        items = buckets[g]
        if not items:
            continue
        c = {"type": "Container", "spacing": "Medium", "separator": True,
             "items": [_txt(f"**{title}**", size="Medium", spacing="None")]}
        for x, vd in sorted(items, key=lambda t: (t[0].price_note == "pro 100 g", t[0].price_chf or 99)):
            v = VENUE_BY_ID[vd.venue_id]
            mark = " (vegan)" if x.vegan else ""
            clim = " (klimafreundlich)" if x.climate == "LOW" else ""
            c["items"].append({
                "type": "ColumnSet", "spacing": "Small", "columns": [
                    {"type": "Column", "width": "stretch", "items": [
                        _txt(f"**{x.name}**{mark}{clim}", spacing="None"),
                        _txt(f"{v.short}" + (f" · {x.description}" if x.description else ""),
                             isSubtle=True, size="Small", spacing="None"),
                    ]},
                    {"type": "Column", "width": "auto", "verticalContentAlignment": "Center",
                     "items": [_txt(chf(x), weight="Bolder")]},
                ]})
        body.append(c)
    # Lokale ohne Daten / geschlossen kurz erwähnen
    missing = [vd for vd in days if vd.venue_id != "foodtrucks" and not (vd.ok and vd.open)]
    if missing:
        body.append(_txt(" · ".join(
            f"{VENUE_BY_ID[vd.venue_id].short}: {'geschlossen' if vd.ok else 'Menü nicht lesbar'}"
            for vd in missing), isSubtle=True, size="Small", separator=True))
    ft = _foodtruck_line(next((v for v in days if v.venue_id == "foodtrucks"), None) or VenueDay("foodtrucks", "", d, open=False))
    if ft:
        body.append(ft)
    body.append(_txt("Klimafreundlich nach food2050", isSubtle=True, size="Small", spacing="Small"))
    fb = fixed_block(d)
    if fb:
        body.append(fb)
    body.append(_footer())
    return _card(body, _actions(days), summary(days))


# Nur auf der Website (Teams-Karten bleiben im 28-KB-Limit und brauchen keinen Preis pro Gericht)
WEB_ONLY = ("naanu", "roots")


def _teams(f):
    return lambda days, weather=None: f([v for v in days if v.venue_id not in WEB_ONLY], weather)


DESIGNS = {"kompakt": _teams(card_kompakt), "schaufenster": _teams(card_schaufenster), "lust": _teams(card_lust)}


def teams_message(card: dict) -> dict:
    """Payload für den Teams-Workflow 'Bei Eingang einer Webhookanforderung im Kanal posten'."""
    return {"type": "message", "attachments": [
        {"contentType": "application/vnd.microsoft.card.adaptive", "contentUrl": None, "content": card}]}
