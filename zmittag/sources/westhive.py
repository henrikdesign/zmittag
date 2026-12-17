"""Adapter für die Westhive Kitchen Zürich Hardturm (westhive.com).

Die Seite listet Angebote als <div class="wh-menu-offer"> mit
  wh-menu-offer__line-1  -> Datum ("Donnerstag, 17.12.2026") oder Kategorie ("Suppe", "Pasta", "Dessert")
  wh-menu-offer__title / __description / __price
Tagesmenüs tragen ein Datum; die "Weekly Specials" gelten für die Woche, in der die Tagesmenüs stehen.
Ein "*" am Titel heisst vegetarisch (Legende auf der Seite).
"""
from __future__ import annotations

import html as htmlmod
import re
from datetime import date
from typing import Callable

from ..models import Dish
from . import retry

URL = "https://www.westhive.com/de/eat-drink/westhive-kitchen-zuerich-hardturm/"
OFFER_RE = re.compile(r'<div class="wh-menu-offer[^"]*">(.*?)(?=<div class="wh-menu-offer[ "]|$)', re.S)
DATE_RE = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{4})")
PRICE_RE = re.compile(r"(\d{1,3}\.\d{2})")


def _field(block: str, name: str) -> str:
    m = re.search(r'class="wh-menu-offer__%s[^"]*">(.*?)</div>' % name, block, re.S)
    if not m:
        return ""
    t = re.sub(r"<[^>]+>", " ", m.group(1))
    return re.sub(r"\s+", " ", htmlmod.unescape(t)).strip()


def offers(page: str) -> list[dict]:
    out = []
    for block in OFFER_RE.findall(page):
        out.append({k: _field(block, k) for k in ("line-1", "title", "description", "price")})
    return out


def _dish(o: dict, line: str) -> Dish:
    title = o["title"]
    veg = title.rstrip().endswith("*")
    title = title.rstrip(" *")
    prices = PRICE_RE.findall(o["price"])
    note = ""
    if len(prices) > 1:
        note = "klein; gross " + prices[1]
    return Dish(name=title, line=line, description=o["description"],
                price_chf=float(prices[0]) if prices else None, price_note=note,
                vegetarian=True if veg else None)


def parse_day(page: str, d: date) -> list[Dish]:
    all_offers = offers(page)
    if not all_offers:
        raise ValueError("Westhive: keine Angebote auf der Seite gefunden (Seite umgebaut?) – "
                         f"{len(page)} Zeichen, Titel: {retry.title(page)}")
    dated, weekly, week_ok = [], [], False
    for o in all_offers:
        m = DATE_RE.search(o["line-1"])
        if m:
            od = date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
            if od.isocalendar()[:2] == d.isocalendar()[:2]:
                week_ok = True
            if od == d:
                dated.append(_dish(o, "Tagesmenü"))
        elif o["title"]:
            weekly.append((o["line-1"], o))
    if not dated:
        return []
    dishes = dated
    if week_ok:
        dishes += [_dish(o, cat or "Wochenspecial") for cat, o in weekly if cat.lower() != "dessert"]
    return dishes


def fetch(d: date, get_text: Callable[[str], str]) -> list[Dish]:
    return parse_day(retry.get(URL, get_text, "wh-menu-offer"), d)
