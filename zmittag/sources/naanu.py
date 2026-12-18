"""Adapter für das Mittagsmenü von naanu (naanu.ch, Startseite).

Die Startseite zeigt nur das Menü des laufenden Tages, z. B.
  «Freitag Mittagsmenu» – dann je Gericht: Name (fett), Beschreibung, evtl. «vegetarisch»/«vegan»/
  «enthält Milchzucker», Preis «CHF 22.50»; am Schluss «Side dishes».
Gelesen wird der sichtbare Text, nicht die HTML-Struktur: so übersteht der Adapter kleine Umbauten.
Steht ein anderer Wochentag im Titel (z. B. nachts noch das Menü von gestern), gibt es nichts.
"""
from __future__ import annotations

import html as htmlmod
import re
from datetime import date
from typing import Callable

from ..models import Dish
from . import retry

URL = "https://naanu.ch/"
DAYS = ["montag", "dienstag", "mittwoch", "donnerstag", "freitag", "samstag", "sonntag"]
HEAD_RE = re.compile(r"\b(montag|dienstag|mittwoch|donnerstag|freitag|samstag|sonntag)\s+mittagsmen[uü]\b", re.I)
PRICE_RE = re.compile(r"^CHF\s*(\d{1,3}(?:[.,]\d{2})?)\s*$", re.I)
END_RE = re.compile(r"^(side dishes|beilagen|impressum|agb)\b", re.I)


def _lines(page: str) -> list[str]:
    t = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", page)
    t = re.sub(r"(?i)<br\s*/?>|</(p|div|h[1-6]|li|strong|span|section)>", "\n", t)
    t = htmlmod.unescape(re.sub(r"<[^>]+>", " ", t))
    return [re.sub(r"\s+", " ", x).strip() for x in t.split("\n") if x.strip()]


def parse_day(page: str, d: date) -> list[Dish]:
    lines = _lines(page)
    start = next((i for i, x in enumerate(lines) if HEAD_RE.search(x)), None)
    if start is None:
        if "naanu" not in page.lower():
            raise ValueError(f"naanu: Seite unerwartet ({len(page)} Zeichen, Titel: {retry.title(page)})")
        return []                                   # heute kein Mittagsmenü auf der Seite
    if HEAD_RE.search(lines[start]).group(1).lower() != DAYS[d.weekday()]:
        return []                                   # Menü eines anderen Tages
    dishes, block = [], []
    for x in lines[start + 1:]:
        if END_RE.match(x):
            break
        m = PRICE_RE.match(x)
        if not m:
            block.append(x)
            continue
        if block:
            name, rest = block[0], block[1:]
            flags = {r.lower() for r in rest}
            desc = " ".join(r for r in rest if r.lower() not in ("vegan", "vegetarisch") and not r.lower().startswith("enthält"))
            vegan = "vegan" in flags
            dishes.append(Dish(name=name, line="Mittagsmenü", description=desc,
                               price_chf=float(m.group(1).replace(",", ".")),
                               vegan=True if vegan else None,
                               vegetarian=True if (vegan or "vegetarisch" in flags) else None))
        block = []
    return dishes


def fetch(d: date, get_text: Callable[[str], str]) -> list[Dish]:
    return parse_day(retry.get(URL, get_text, "naanu"), d)
