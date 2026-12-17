"""Adapter für das Restaurant Viadukt (www.restaurant-viadukt.ch/mittag).

Die Seite listet pro Wochentag einen Block <div id="donnerstag" class="dailymenu">
mit "MENU I/II/III" und "VIADUKT SPECIAL", je Titel in <strong>, Gericht, "CHF 25.00".
Achtung: Die Seite nennt kein Datum – sie zeigt immer die laufende Woche.
"""
from __future__ import annotations

import html as htmlmod
import re
from datetime import date
from typing import Callable

from ..models import Dish
from . import retry

URL = "https://www.restaurant-viadukt.ch/mittag"
DAYS = ["montag", "dienstag", "mittwoch", "donnerstag", "freitag", "samstag", "sonntag"]
PRICE_RE = re.compile(r"^CHF\s*(\d{1,3}(?:\.\d{2})?)$", re.I)
SMALL = {"mit", "und", "an", "auf", "di", "de", "al", "alla", "im", "in", "vom", "von", "oder"}


def _block(page: str, day: str) -> str | None:
    # Block reicht bis zum nächsten Tagesblock (oder Seitenende). Achtung: das Wochenende heisst "samstag_sonntag".
    m = re.search(r'<div id="%s" class="dailymenu">(.*?)(?=<div id="[a-z_]+" class="dailymenu"|</main>|$)' % day,
                  page, re.S | re.I)
    if not m:
        return None
    inner = re.search(r'class="dailymenu-text">(.*)', m.group(1), re.S)
    return inner.group(1) if inner else None


def _lines(fragment: str) -> list[str]:
    t = re.sub(r"<\s*br\s*/?>|</p>", "\n", fragment, flags=re.I)
    t = re.sub(r"<[^>]+>", "", t)
    t = htmlmod.unescape(t).replace("\xa0", " ")
    return [re.sub(r"\s+", " ", ln).strip() for ln in t.split("\n") if ln.strip()]


def _sentence(s: str) -> str:
    """'LASAGNE BOLOGNESE (RIND, SCHWEIN, CH)' -> 'Lasagne Bolognese (Rind, Schwein, CH)'."""
    raw = s.lower().split()
    words = []
    for i, w in enumerate(raw):
        core = w.strip("(),")
        nxt = raw[i + 1].strip("(),") if i + 1 < len(raw) else ""
        if core in ("ch", "at", "fr", "de", "it") and ("(" in w or ")" in w or "," in w) and i:
            w = w.replace(core, core.upper())
        elif i and core not in SMALL and re.search(r"(er|em|en|es)$", core) and len(core) > 4 \
                and nxt and nxt not in SMALL and not raw[i + 1].startswith("(") and not w.endswith(","):
            pass  # vermutlich Adjektiv vor einem Substantiv ("geschmorten Peperoni") -> klein lassen
        elif i == 0 or core not in SMALL:
            w = re.sub(r"^([(]?)(\w)", lambda m: m.group(1) + m.group(2).upper(), w)
        # Wortteile nach Bindestrich gross: "kürbis-eintopf" -> "Kürbis-Eintopf"
        w = re.sub(r"-(\w)", lambda m: "-" + m.group(1).upper(), w)
        words.append(w)
    return " ".join(words)


def parse_day(page: str, d: date) -> list[Dish]:
    block = _block(page, DAYS[d.weekday()])
    if block is None:
        if 'class="dailymenu"' not in page:
            t = re.search(r"<title>(.*?)</title>", page, re.S)
            raise ValueError("Viadukt: keine Tagesmenüs auf der Seite gefunden (Seite umgebaut?) – "
                             f"{len(page)} Zeichen, Titel: {(t.group(1).strip()[:80] if t else '–')}")
        return []
    lines = _lines(block)
    included = ""
    dishes: list[Dish] = []
    cur_line, text = None, []
    for ln in lines:
        up = ln.upper()
        if "INKLUSIVE" in up and not dishes and cur_line is None:
            included = _sentence(ln.replace(" INKLUSIVE", "").replace("INKLUSIVE", "")).strip()
            continue
        if re.match(r"^(MENU\s+[IVX]+|VIADUKT SPECIAL)$", up.strip()):
            cur_line = "Special" if "SPECIAL" in up else "Menü " + up.split()[-1]
            text = []
            continue
        m = PRICE_RE.match(ln)
        if m and cur_line:
            raw = " ".join(text)
            vegan = "(VEGAN" in raw.upper()
            raw = re.sub(r"\s*\(VEGAN\)?", "", raw, flags=re.I).strip()
            full = _sentence(raw)
            # Titel kurz halten: "Weissweinrisotto" | "mit Stracciatella …"
            parts = re.split(r",? (?=(?:mit|an|auf) )", full, maxsplit=1)
            dishes.append(Dish(
                name=parts[0], description=parts[1] if len(parts) > 1 else "",
                line=cur_line, price_chf=float(m.group(1)),
                vegan=vegan or None, vegetarian=True if vegan else None,
                included=included if cur_line != "Special" else "",
            ))
            cur_line, text = None, []
            continue
        if cur_line:
            text.append(ln)
    return dishes


def fetch(d: date, get_text: Callable[[str], str]) -> list[Dish]:
    return parse_day(retry.get(URL, get_text, 'class="dailymenu"'), d)
