"""Adapter für Quartier5 (Hardturmstrasse 126): Mittagsmenüs aus der Lunchgate-Menübox.

quartier5.ch/mittagsmenue bettet die Lunchgate-Menübox ein (Restaurant-ID 10847, siehe Abo-Link
«Mittagsmenüs abonnieren»). Die Box zeigt Reiter pro Tag («Heute», dann Wochentage); pro Menülinie
eine Überschrift (VEGI PLATE, DAILY PLATE, BUSINESS LUNCH, KLASSIKER …) und darunter Zeilen:
  «KLEINER QUARTIER5 SALAT / TAGESSUPPE + …»   – inbegriffene Vorspeise
  «TAGLIATELLE MIT RINDSFLEISCH …»             – das Gericht
  «+ RACLETTE KÄSE CHF 4»                       – Zuschlag (optional)
  «CHF 26.90» bzw. «26.90» (Präfix per CSS)     – Preis
Gesehen am 21.12.2026. Gelesen wird nur der erste Reiter, und nur wenn er «Heute» heisst.
"""
from __future__ import annotations

import html as htmlmod
import logging
import re
from datetime import date
from typing import Callable

from ..models import Dish

def box_url(gid: int) -> str:
    """Lunchgate-Menübox eines Restaurants (ID aus dem Abo-Link «Mittagsmenüs abonnieren»)."""
    return f"https://api2.lunchgate.ch/menu/box/id/{gid}/alacarte/no/type/standardpremium/lang/de/"


URL = box_url(10847)
PAGE = "https://www.quartier5.ch/mittagsmenue"

PRICE_RE = re.compile(r"^(?:CHF\s*)?(\d{1,3}\.\d{2})$")   # «CHF 19.50» oder «19.50»
TAB_RE = re.compile(r'<li[^>]*class="[^"]*tab[^"]*"[^>]*>\s*<a[^>]*>(.*?)</a>', re.S | re.I)
H2_RE = re.compile(r"<h2[^>]*>(.*?)</h2>", re.S | re.I)
STARTER_RE = re.compile(r"TAGESSUPPE|SALAT\s*/|SUPPE ODER SALAT|SALAT ODER", re.I)


def _text(s: str) -> str:
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"[ \t\r\f\v]+", " ", htmlmod.unescape(s)).strip()


# Quartier5 schreibt alles in GROSSBUCHSTABEN. Für normale Schreibung: Nomen gross, Funktionswörter und
# Adjektive/Partizipien klein. Kleingeschrieben wird nur, was in diesen Listen steht – im Zweifel gross (Nomen sind
# auf Menükarten die Mehrheit).
SMALL = {"mit", "und", "an", "am", "auf", "aus", "im", "in", "von", "vom", "zum", "zur", "der", "die", "das", "dem", "den",
         "des", "ein", "eine", "einer", "einem", "einen", "oder", "sowie", "dazu", "nach", "art", "à", "la", "le", "al",
         "alla", "di", "del", "con", "e", "serviert", "gefüllt", "begleitet", "verfeinert", "rosa", "vegan", "vegi",
         "vegetarisch", "vegetarische", "gross", "grosse", "klein", "auf", "über", "unter", "dazu", "je", "pro"}
ADJ_STEMS = ("hausgemacht", "gegrillt", "knusprig", "gebraten", "gebacken", "geschmort", "gefüllt", "frisch", "fein",
             "cremig", "zart", "saftig", "klein", "gross", "gemischt", "scharf", "würzig", "mariniert", "paniert",
             "glasiert", "geräuchert", "sautiert", "geröstet", "gedämpft", "warm", "kalt", "italienisch", "vegetarisch",
             "aromatisch", "hell", "dunkel", "luftig", "sämig", "pikant", "mild", "süss", "sauer", "bunt", "jung",
             "confiert", "gratiniert", "pochiert", "gehobelt", "geschnitten", "lauwarm", "kross", "zitronig")
KEEP_UP = {"CHF", "BBQ", "XXL", "CH", "NOR", "DE", "FR", "IT", "AT", "EU", "USA", "UK", "IRL", "NZ", "FAO", "MSC", "ASC"}   # Preise, Herkunftsländer, Labels


def _word(w: str, first: bool) -> str:
    if not re.search(r"[A-ZÄÖÜ]", w) or re.sub(r"\W", "", w) in KEEP_UP:
        return w
    low = w.lower()
    core = re.sub(r"^\W+|\W+$", "", low)
    if core == "gr":                     # «(200 GR)» -> «(200 g)»
        return low.replace("gr", "g")
    if not first and (core in SMALL or core.startswith(ADJ_STEMS)):
        return low
    # ersten Buchstaben gross (auch nach Klammer) und bei Wortteilen: Marsala-Trüffelsauce
    return "-".join(re.sub(r"[a-zäöüéèàâêîôûç]", lambda m: m.group(0).upper(), p, count=1) for p in low.split("-"))


def nice(s: str) -> str:
    """Grossbuchstaben-Wörter in normale Schreibung bringen; normal geschriebene Wörter bleiben unverändert."""
    words = s.split(" ")
    # nur Wörter in Grossbuchstaben anfassen (eine Zeile kann gemischt sein: «KLEINER … SALAT + Hausgemachter Apfelstrudel»)
    return " ".join(_word(w, i == 0 or words[i - 1].endswith((".", ":", "|", "/", "+"))) if w == w.upper() else w
                    for i, w in enumerate(words))


def _lines(block: str) -> list[str]:
    spans = re.findall(r"<span[^>]*>(.*?)</span>", block, re.S | re.I)
    parts = spans if spans else [block]
    out: list[str] = []
    for p in parts:
        out += [nice(ln.strip()) for ln in _text(p).split("\n") if ln.strip()]
    return out


def first_tab(page: str) -> str:
    m = TAB_RE.search(page)
    return _text(m.group(1)) if m else ""


def parse_today(page: str) -> list[Dish]:
    heads = list(H2_RE.finditer(page))
    if not heads:
        raise ValueError(f"Quartier5: keine Menülinien gefunden ({len(page)} Zeichen)")
    tab = first_tab(page)
    if tab and tab.lower() != "heute":
        return []                     # Box zeigt einen anderen Tag zuerst (z. B. am Wochenende)
    # Nur den ersten Reiter lesen: endet beim zweiten Tab-Inhalt, falls es einen gibt
    end2 = re.search(r'id="tab-container_2"', page)
    stop = end2.start() if end2 else len(page)
    dishes: list[Dish] = []
    for i, h in enumerate(heads):
        if h.start() >= stop:
            break
        nxt = heads[i + 1].start() if i + 1 < len(heads) else stop
        block = page[h.end():min(nxt, stop)]
        title = nice(_text(h.group(1))) if _text(h.group(1)).isupper() and len(_text(h.group(1))) > 30 else _text(h.group(1))
        # Zwei Arten, die Box zu füllen: Quartier5 setzt die Menülinie («VEGI PLATE») als Überschrift und das Gericht
        # darunter; andere (z. B. Big Ben) setzen das Gericht als Überschrift und darunter nur Beschreibung und Preis.
        label = title.isupper() and len(title) <= 30
        price, starter, extras, names = None, "", [], []
        for ln in _lines(block):
            pm = PRICE_RE.match(ln)
            if pm and price is None:
                price = float(pm.group(1))
            elif STARTER_RE.search(ln) and not names:
                starter = ln
            elif ln.startswith("+"):
                extras.append(ln)
            elif "abonnieren" in ln.lower() or "lunchgate" in ln.lower():
                continue
            else:
                names.append(ln)
        if not label:
            names, line = [title] + names, "Mittagsmenü"
        if not names:
            continue
        if label:
            line = " ".join(w.capitalize() for w in title.split())
        dishes.append(Dish(
            name=names[0], line=line, description=" ".join(names[1:] + extras),
            price_chf=price, included=re.split(r"\s+\+\s+", starter)[0].strip() if starter else "",
            vegetarian=True if re.search(r"\bvegi\b|vegetarisch|vegan", title, re.I) else None))
    if not dishes:
        logging.warning("Quartier5: Menübox ohne lesbare Gerichte, Anfang: %r", _text(page)[:400])
    return dishes


def fetch(d: date, get_text: Callable[[str], str], gid: int = 10847) -> list[Dish]:
    return parse_today(get_text(box_url(gid)))
