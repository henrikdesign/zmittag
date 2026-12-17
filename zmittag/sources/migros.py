"""Adapter für Migros Topolino: Wochen-PDF (PowerPoint-Export) lesen.

Die Topolino-Seite verlinkt zwei PDFs (diese und nächste Woche); die Links wechseln jede
Woche. Wir holen daher immer zuerst die Seite, lesen alle /media/…pdf-Links und nehmen das
PDF, das den gesuchten Tag enthält.

Layout: Spalten "Mittags-Hit" | "Globetrotter" | "Veggie", Zeilen Montag…Freitag.
Pro Zelle: Titel, Beilagen (mit |), Preis (13.90), Herkunft (Fleisch: Schweiz).
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass
from datetime import date
from typing import Callable, Iterable, Optional

from ..models import Dish

WEEKDAYS = ["montag", "dienstag", "mittwoch", "donnerstag", "freitag"]
MONTHS = {m: i + 1 for i, m in enumerate(
    ["januar", "februar", "märz", "april", "mai", "juni", "juli",
     "august", "september", "oktober", "november", "dezember"])}
PRICE_RE = re.compile(r"^\d{1,2}\.\d{2}$")
DATE_RE = re.compile(r"^(\d{1,2})\.\s*([A-Za-zäöüÄÖÜ]+)")
PDF_LINK_RE = re.compile(r'href="([^"]*/media/[^"]+\.pdf)"', re.I)
SKIP_LINK = ("produktinformation", "allergen")


@dataclass
class Word:
    x: float
    top: float      # von oben gemessen
    size: float
    text: str


# ---------------------------------------------------------------- Links
def pdf_links(html: str, base: str = "https://www.betriebsrestaurants-migros.ch") -> list[str]:
    seen, out = set(), []
    for href in PDF_LINK_RE.findall(html):
        if any(s in href.lower() for s in SKIP_LINK):
            continue
        url = href if href.startswith("http") else base + href
        if url not in seen:
            seen.add(url)
            out.append(url)
    return out


# ---------------------------------------------------------------- PDF -> Wörter
def words_from_pdf(pdf_bytes: bytes) -> list[Word]:
    import pdfplumber  # erst hier, damit Tests ohne PDF schnell bleiben

    words: list[Word] = []
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        page = pdf.pages[0]
        for w in page.extract_words(extra_attrs=["size"], keep_blank_chars=False, use_text_flow=False):
            words.append(Word(w["x0"], w["top"], w["size"], w["text"]))
    return words


# ---------------------------------------------------------------- Layout -> Gerichte
def _lines(words: Iterable[Word], tol: float = 4.0) -> list[str]:
    rows: list[list[Word]] = []
    for w in sorted(words, key=lambda w: (w.top, w.x)):
        if rows and abs(rows[-1][0].top - w.top) <= tol:
            rows[-1].append(w)
        else:
            rows.append([w])
    out = []
    for r in rows:
        t = " ".join(w.text.strip() for w in sorted(r, key=lambda w: w.x) if w.text.strip())
        t = re.sub(r"\s+", " ", t).strip()
        if t:
            out.append(t)
    return out


def _clean(s: str) -> str:
    s = re.sub(r"\s*\|\s*", ", ", s).strip(" ,|")
    return re.sub(r"\s+", " ", s)


def _infer_year(day: int, month: int, ref: date) -> int:
    best = None
    for y in (ref.year - 1, ref.year, ref.year + 1):
        try:
            cand = date(y, month, day)
        except ValueError:
            continue
        if best is None or abs((cand - ref).days) < abs((best - ref).days):
            best = cand
    return best.year if best else ref.year


def parse_week(words: list[Word], ref: date) -> dict[date, list[Dish]]:
    # Fusszeilen und Mini-Texte raus: alles deutlich kleiner als die Fliesstextgrösse
    sizes = sorted(w.size for w in words)
    body_size = sizes[len(sizes) // 2] if sizes else 0
    body = [w for w in words if w.size >= 0.75 * body_size]

    # Spaltenköpfe finden
    head = {}
    for w in body:
        t = re.sub(r"[^a-zäöü]", "", w.text.lower())   # "Mittags-Hit" kommt je nach Extraktor verdreht
        if t.startswith("mittag") and "Mittags-Hit" not in head:
            head["Mittags-Hit"] = w
        elif t.startswith("globetrotter"):
            head["Globetrotter"] = w
        elif t.startswith("veggie"):
            head["Veggie"] = w
    if len(head) < 2:
        raise ValueError("Topolino-PDF: Spaltenköpfe nicht gefunden (Layout geändert?)")
    cols = sorted(head.items(), key=lambda kv: kv[1].x)
    head_bottom = max(w.top for _, w in cols) + 10
    left_edge = min(w.x for _, w in cols) - 15

    # Wochentage (linke Spalte)
    days = sorted([w for w in body if w.x < left_edge and w.text.strip().lower() in WEEKDAYS and w.top > head_bottom],
                  key=lambda w: w.top)
    if not days:
        raise ValueError("Topolino-PDF: keine Wochentage gefunden")
    # Unteres Ende der Tabelle: Buffet-Überschriften
    footer_top = min([w.top for w in body if w.text.lower().startswith(("salatbuffet", "marktbuffet"))] or [1e9])

    result: dict[date, list[Dish]] = {}
    for i, dw in enumerate(days):
        top = dw.top - 3
        bottom = days[i + 1].top - 3 if i + 1 < len(days) else footer_top - 3
        # Datum unter dem Wochentag
        label = [w for w in body if w.x < left_edge and top <= w.top < bottom and w is not dw]
        dd = None
        for line in _lines(label):
            m = DATE_RE.match(line)
            if m and m.group(2).lower() in MONTHS:
                dn, mn = int(m.group(1)), MONTHS[m.group(2).lower()]
                dd = date(_infer_year(dn, mn, ref), mn, dn)
                break
        if dd is None:
            continue

        dishes: list[Dish] = []
        for ci, (cname, cw) in enumerate(cols):
            x0 = cw.x - 15
            x1 = cols[ci + 1][1].x - 15 if ci + 1 < len(cols) else 1e9
            cell = [w for w in body if x0 <= w.x < x1 and top <= w.top < bottom]
            lines = _lines(cell)
            if not lines or lines[0].lower().startswith("geschlossen"):
                continue
            title, desc, included, origin, price = lines[0], [], "", "", None
            seen_price = False
            for ln in lines[1:]:
                if PRICE_RE.match(ln):
                    price, seen_price = float(ln), True
                elif re.search(r"men[üu]salat|suppe", ln, re.I) and not seen_price:
                    included = _clean(ln)
                elif seen_price and ":" in ln:
                    origin = _clean(ln)
                elif not seen_price:
                    desc.append(ln)
            dishes.append(Dish(
                name=_clean(title),
                line=cname,
                description=_clean(" ".join(desc)),
                price_chf=price,
                vegetarian=True if cname == "Veggie" else (False if origin else None),
                origin=origin,
                included=included,
            ))
        result[dd] = dishes
    return result


# ---------------------------------------------------------------- Abruf
def fetch(page_url: str, d: date, get_text: Callable[[str], str],
          get_bytes: Callable[[str], bytes]) -> tuple[list[Dish], Optional[str]]:
    """Liefert (Gerichte, PDF-URL). Leere Liste, wenn kein PDF den Tag enthält."""
    links = pdf_links(get_text(page_url))
    if not links:
        raise ValueError("Topolino: keine PDF-Links auf der Seite gefunden")
    errors = []
    for url in links:
        try:
            week = parse_week(words_from_pdf(get_bytes(url)), ref=d)
        except Exception as e:  # noqa: BLE001
            errors.append(f"{url}: {e}")
            continue
        if d in week:
            return week[d], url
    if errors and len(errors) == len(links):
        raise ValueError("Topolino: " + "; ".join(errors))
    return [], None
