"""Adapter für Roots Kitchen in den On Labs (rootsandfriends.com/food/RootsKitchen).

Die Seite zeigt als Text:
  «Tagesmenü von 11.30 bis 14.00 Uhr» – Gericht, Beschreibung, «Allergene: …», Preis «19.90»
  «Buffet …» – «4.10 / 100g»
  «Weekly Menu 14. Dez. - 20. Dez.» – je Wochentag: «Montag», Gericht, Beschreibung, «Allergene: …»
Das Gericht des Tages kommt aus dem Wochenmenü (so stimmt es auch nachts schon für den neuen Tag).
Den Preis gibt es nur im Abschnitt «Tagesmenü»; er wird übernommen, wenn dort dasselbe Gericht steht.
Alles ist vegan (Roots ist ein veganes Lokal).
"""
from __future__ import annotations

import html as htmlmod
import re
from datetime import date
from typing import Callable, Optional

from ..models import Dish
from . import retry

URL = "https://rootsandfriends.com/food/RootsKitchen"
DAYS = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
MONTHS = {"jan": 1, "feb": 2, "mär": 3, "mar": 3, "apr": 4, "mai": 5, "jun": 6, "jul": 7, "aug": 8,
          "sep": 9, "okt": 10, "nov": 11, "dez": 12}
RANGE_RE = re.compile(r"(\d{1,2})\.\s*([A-Za-zä]{3})[a-zä]*\.?\s*[-–]\s*(\d{1,2})\.\s*([A-Za-zä]{3})", re.I)
PRICE_RE = re.compile(r"^(\d{1,3}\.\d{2})$")
BUFFET_RE = re.compile(r"^(\d{1,2}\.\d{2})\s*/\s*100\s*g$", re.I)


def _lines(page: str) -> list[str]:
    t = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", page)
    t = re.sub(r"(?i)<br\s*/?>|</(p|div|h[1-6]|li|button|span|section)>", "\n", t)
    t = htmlmod.unescape(re.sub(r"<[^>]+>", " ", t))
    return [re.sub(r"\s+", " ", x).strip() for x in t.split("\n") if x.strip()]


def _week(lines: list[str], d: date) -> Optional[tuple[date, date]]:
    for x in lines:
        m = RANGE_RE.search(x)
        if m and (m.group(2).lower() in MONTHS) and (m.group(4).lower() in MONTHS):
            m1, m2 = MONTHS[m.group(2).lower()], MONTHS[m.group(4).lower()]
            y1 = d.year - 1 if (m1 == 12 and d.month == 1) else d.year
            y2 = d.year + 1 if (m2 == 1 and d.month == 12) else d.year
            return date(y1, m1, int(m.group(1))), date(y2, m2, int(m.group(3)))
    return None


def parse_day(page: str, d: date) -> list[Dish]:
    lines = _lines(page)
    # Überschrift «Weekly Menu» mit dem Datumsbereich in derselben oder einer der nächsten Zeilen
    wi = next((i for i, x in enumerate(lines)
               if ("weekly menu" in x.lower() or x.lower().startswith("wochenmen")) and _week(lines[i:i + 3], d)), None)
    if wi is None:
        k = page.find("Weekly Menu")
        snippet = re.sub(r"\s+", " ", page[max(0, k - 150):k + 250]) if k >= 0 else ""
        raise ValueError(f"Roots: kein Wochenmenü gefunden ({len(page)} Zeichen, Titel: {retry.title(page)}, "
                         f"Umfeld: {snippet!r})")
    wk = _week(lines[wi:wi + 3], d)
    if not wk or not (wk[0] <= d <= wk[1]):
        return []                                    # Wochenmenü einer anderen Woche
    day = DAYS[d.weekday()]
    try:
        k = lines.index(day, wi)
    except ValueError:
        return []
    name = lines[k + 1] if k + 1 < len(lines) else ""
    rest = []
    for x in lines[k + 2:]:
        if x in DAYS:
            break
        rest.append(x)
    desc = " ".join(x for x in rest if not x.lower().startswith("allergene"))
    allergens = [a.strip() for x in rest if x.lower().startswith("allergene") for a in x.split(":", 1)[1].split(",")]

    price, buffet = None, None
    ti = next((i for i, x in enumerate(lines[:wi]) if x.lower().startswith("tagesmen")), None)
    if ti is not None:
        block = lines[ti + 1:wi]
        p = next((PRICE_RE.match(x) for x in block if PRICE_RE.match(x)), None)
        if p and name and any(x == name for x in block):
            price = float(p.group(1))
    for x in lines[:wi]:
        b = BUFFET_RE.match(x)
        if b:
            buffet = float(b.group(1))
    out = [Dish(name=name, line="Tagesmenü", description=desc, price_chf=price, vegan=True, vegetarian=True,
                allergens=allergens)] if name else []
    if buffet:
        out.append(Dish(name="Buffet", line="Buffet", description="warm und kalt, nach Gewicht",
                        price_chf=buffet, price_note="pro 100 g", vegan=True, vegetarian=True))
    return out


def fetch(d: date, get_text: Callable[[str], str]) -> list[Dish]:
    return parse_day(retry.get(URL, get_text, "Weekly Menu"), d)
