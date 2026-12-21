import json
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
FIX = ROOT / "tests" / "fixtures"

THU = date(2026, 12, 17)


def rsc_html(payload: str, chunks: int = 3) -> str:
    """Baut HTML wie von Next.js: Payload in mehrere self.__next_f.push-Stücke zerteilt."""
    n = max(1, len(payload) // chunks)
    parts = [payload[i:i + n] for i in range(0, len(payload), n)]
    scripts = "".join(f"<script>self.__next_f.push([1,{json.dumps(p)}])</script>" for p in parts)
    return f"<html><body><script>self.__next_f.push([0])</script>{scripts}</body></html>"


def fixture_text(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8").strip() + "\n"


@pytest.fixture
def molki_day_html():
    # Davor eine Import-Zeile, wie im echten Payload
    return rsc_html('37:I[108306,["a","b"],"default"]\n' + fixture_text("molki_day_2026-12-17.rsc"))


@pytest.fixture
def molki_week_html():
    return rsc_html(fixture_text("molki_week_51_trimmed.rsc"))


@pytest.fixture
def tonino_day_html():
    return rsc_html(fixture_text("tonino_day_2026-12-17.rsc"))


@pytest.fixture
def topolino_runs():
    return json.loads((FIX / "topolino_kw51_runs.json").read_text(encoding="utf-8"))


def make_topolino_pdf(runs_json: dict) -> bytes:
    """PDF mit denselben Textpositionen wie das echte Topolino-PDF (810 x 1440 pt)."""
    import io

    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(810, runs_json["page_height"]))
    for x, y, font, size, text in runs_json["runs"]:
        c.setFont("Helvetica-Bold" if font in ("F2", "F4") else "Helvetica", size)
        c.drawString(x, y, text)
    c.save()
    return buf.getvalue()


def make_markthalle_pdf(day: str = "17. DEZEMBER 2026") -> bytes:
    """PDF im Aufbau der Markthalle-Mittagskarte (A4): Titel links, Preis rechts, gebogene Stempelschrift."""
    import io

    from reportlab.pdfgen import canvas

    rows = [("MITTAGSKARTE VOM " + day, None, 15), ("VORSPEISEN", None, 13), ("Salat oder Suppe kombinierbar", "4.50", 11),
            ("PLATS DU JOUR", None, 13), ("Rigatoni von Pasta Mercato", "21.00", 11),
            ("mit sautierten Shiitake, Schwarzwurzeln,", None, 9), ("Chili und Bio Onsen Ei", None, 9),
            ("PLATS DE LA SEMAINE", None, 13), ("Vegi-Omelette", "20.50", 11), ("mit Gemüse, Pilzen und Bergkäse", None, 9),
            ("Rindstatar mit getoastetem Baguette 100g / 200g", "24.00 / 39.50", 11), ("mit Pommes frites + 9.50", None, 9),
            ("Über Zutaten die Allergien auslösen können", None, 8)]
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(595, 842))
    y = 760
    for text, price, size in rows:
        c.setFont("Helvetica-Bold" if price else "Helvetica", size)
        c.drawString(60, y, text)
        if price:
            c.drawRightString(540, y, price)
        y -= size + 9
    c.saveState(); c.translate(430, 700); c.rotate(35)      # schräge Stempelschrift wie beim QR-Code
    c.setFont("Helvetica", 7); c.drawString(0, 0, "Unsere Tagesgerichte können auch hier bestellt werden.")
    c.restoreState()
    c.save()
    return buf.getvalue()


TOPOLINO_PAGE_HTML = """
<a href="/media/41bnggrw/menuplan-herdern.pdf" class="dl">pdf (115.4 KB)</a>
<a href="/media/30hekkvy/kw52_menuplan_screen.pdf" class="dl">pdf (115.3 KB)</a>
<a href="/media/s3cbmcv3/kg_gg_produktinformationen_de_eng_stand_v1_2027_a4_high.pdf">Allergene</a>
"""


@pytest.fixture
def fake_web(molki_day_html, molki_week_html, tonino_day_html, topolino_runs):
    """Simuliert alle Quellen mit den echten Daten vom 17.12.2026."""
    pdf = make_topolino_pdf(topolino_runs)
    pages = {
        "mensa-molki/menu/day": molki_day_html,
        "mensa-molki/menu/week": molki_week_html,
        "bistro-tonino/menu/day": tonino_day_html,
        "topolino/info-menueplan": TOPOLINO_PAGE_HTML,
        "restaurant-viadukt.ch/mittag": (FIX / "viadukt_mittag_kw51.html").read_text(encoding="utf-8"),
        "westhive-kitchen-zuerich-hardturm": (FIX / "westhive_hardturm_2026-12-17.html").read_text(encoding="utf-8"),
        "rootsandfriends.com/food/RootsKitchen": (FIX / "roots_kitchen_2026-12-18.html").read_text(encoding="utf-8"),
        "lunchgate.ch/menu/box/id/956": (FIX / "bigben_box_2026-12-21.html").read_text(encoding="utf-8"),
        "lunchgate.ch/menu/box/id/10847": (FIX / "quartier5_box_2026-12-21.html").read_text(encoding="utf-8"),
        "naanu.ch": (FIX / "naanu_home_2026-12-18.html").read_text(encoding="utf-8").replace("Freitag Mittagsmenu", "Donnerstag Mittagsmenu"),
    }
    calls = []

    def get_text(url):
        calls.append(url)
        # food2050 liefert für Tage ohne Plan eine leere Tageskarte (z. B. in den Ferien)
        if "/menu/day/" in url and "date=2026-12-17" not in url:
            day = url.split("date=")[1]
            return rsc_html('25:["$","$L37",null,{"dateLocal":"%sT00:00:00+01:00","card":{"items":[],"channels":[]}}]\n' % day)
        for k, v in pages.items():
            if k in url:
                return v
        raise IOError(f"404 {url}")

    def get_bytes(url):
        calls.append(url)
        if "menuplan-herdern" in url:
            return pdf
        if "api2.lunchgate.ch" in url:
            return make_markthalle_pdf()
        if "kw52" in url:
            raise IOError("404")
        raise IOError(f"404 {url}")

    get_text.calls = calls
    return get_text, get_bytes


@pytest.fixture(autouse=True)
def _no_weather_wait(monkeypatch):
    from zmittag import weather
    monkeypatch.setattr(weather, "PAUSE", 0)
    from zmittag.sources import retry
    monkeypatch.setattr(retry, "PAUSE", 0)
