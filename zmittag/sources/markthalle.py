"""Adapter für das Restaurant Markthalle im Viadukt: tägliche Mittagskarte (PDF über Lunchgate).

restaurant-markthalle.ch/essen-trinken/ verlinkt «zu unseren Mittagsmenüs» auf eine Lunchgate-Vorlage,
die immer die Karte des laufenden Tages als PDF ausgibt (Titel «Menucard JJJJ-MM-TT»).

Aufbau (gesehen am 21.12.2026):
  MITTAGSKARTE VOM 21. DEZEMBER 2026
  VORSPEISEN            – Salat/Suppe, Tagessuppe, Marktsalat (lassen wir weg)
  PLATS DU JOUR         – Tagesgerichte: «Titel  Preis», darunter 1–2 Zeilen Beschreibung
  PLATS DE LA SEMAINE   – Wochengerichte, gleicher Aufbau; «24.00 / 39.50» = klein / gross
  Über Zutaten …        – Fusszeile
Rechts oben steht ein runder QR-Stempel mit gebogener Schrift; schräge Zeichen werden verworfen.
"""
from __future__ import annotations

import io
import re
from datetime import date
from typing import Callable

from ..models import Dish
from .migros import MONTHS, Word, _lines

URL = "https://api2.lunchgate.ch/menu/template/g/10618/t/3475"
PAGE = "https://www.restaurant-markthalle.ch/essen-trinken/"

HEAD_RE = re.compile(r"MITTAGSKARTE\s+VOM\s+(\d{1,2})\.\s*([A-Za-zÄÖÜäöü]+)\s+(\d{4})", re.I)
TITLE_RE = re.compile(r"^(?P<name>[A-ZÄÖÜ0-9].*?\S)\s+(?P<p1>\d{1,3}\.\d{2})(?:\s*/\s*(?P<p2>\d{1,3}\.\d{2}))?$")
SECTIONS = {"PLATS DU JOUR": "Tagesgericht", "PLATS DE LA SEMAINE": "Wochengericht", "VORSPEISEN": None}


def words_from_pdf(pdf_bytes: bytes) -> list[Word]:
    import pdfplumber

    out: list[Word] = []
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        page = pdf.pages[0].filter(lambda o: o.get("object_type") != "char" or o.get("upright", True))
        for w in page.extract_words(extra_attrs=["size"], keep_blank_chars=False, use_text_flow=False):
            out.append(Word(w["x0"], w["top"], w["size"], w["text"]))
    return out


def card_date(lines: list[str]) -> date | None:
    for ln in lines:
        m = HEAD_RE.search(ln)
        if m and m.group(2).lower() in MONTHS:
            return date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1)))
    return None


def parse_lines(lines: list[str], d: date) -> list[Dish]:
    cd = card_date(lines)
    if cd is None:
        raise ValueError(f"Markthalle: kein Datum «Mittagskarte vom …» gefunden ({len(lines)} Zeilen)")
    if cd != d:
        return []                       # Karte eines anderen Tages (z. B. Samstag: Brunch)
    dishes: list[Dish] = []
    section, cur = None, None
    for ln in lines:
        up = ln.upper()
        hit = next((k for k in SECTIONS if up.startswith(k)), None)
        if hit:
            section, cur = SECTIONS[hit], None
            continue
        if up.startswith("ÜBER ZUTATEN") or up.startswith("UEBER ZUTATEN"):
            break
        if not section:
            continue
        m = TITLE_RE.match(ln)
        if m and "+" not in ln:
            cur = Dish(name=m["name"], line=section, price_chf=float(m["p1"]),
                       price_note=f"klein; gross {m['p2']}" if m["p2"] else "")
            dishes.append(cur)
        elif cur:
            cur.description = (cur.description + " " + ln).strip()
    for x in dishes:
        x.description = re.sub(r"\s+,", ",", x.description)
        if re.search(r"\bvegi\b|vegetarisch", x.name, re.I):
            x.vegetarian = True
    return dishes


def fetch(d: date, get_bytes: Callable[[str], bytes]) -> list[Dish]:
    lines = _lines(words_from_pdf(get_bytes(URL)))
    return parse_lines(lines, d)
