from datetime import date

import pytest

from zmittag.sources import migros as m
from conftest import THU, TOPOLINO_PAGE_HTML, make_topolino_pdf


def words_from_runs(rj):
    H = rj["page_height"]
    return [m.Word(x, H - y, size, text) for x, y, _f, size, text in rj["runs"]]


def test_links_skip_allergen_pdf():
    links = m.pdf_links(TOPOLINO_PAGE_HTML)
    assert links == [
        "https://www.betriebsrestaurants-migros.ch/media/41bnggrw/menuplan-herdern.pdf",
        "https://www.betriebsrestaurants-migros.ch/media/30hekkvy/kw52_menuplan_screen.pdf",
    ]


def test_parse_week_from_runs(topolino_runs):
    week = m.parse_week(words_from_runs(topolino_runs), ref=THU)
    assert sorted(week) == [date(2026, 12, d) for d in (14, 15, 16, 17, 18)]
    thu = week[THU]
    assert [d.name for d in thu] == ["Lachsfilet", "Raclette", "Vegiteller, Spiegelei"]
    lachs, rac, veg = thu
    assert lachs.price_chf == 13.90 and lachs.line == "Mittags-Hit"
    assert lachs.description == "Weissweinsauce, Safranrisotto, Ofentomate"
    assert lachs.origin == "Fisch: Zucht, Norwegen"
    assert rac.price_chf == 22.50 and rac.line == "Globetrotter"
    assert veg.vegetarian is True and veg.price_chf == 12.50
    assert veg.description == "Rahmspinat, Salzkartoffeln"


def test_included_side_is_separated(topolino_runs):
    mon = m.parse_week(words_from_runs(topolino_runs), ref=THU)[date(2026, 12, 14)]
    stroganoff = mon[2]
    assert stroganoff.name == "Kichererbsen Stroganoff"
    assert stroganoff.included == "Menüsalat oder Suppe"
    assert stroganoff.description == "Kartoffelstock"


def test_closed_station_is_skipped(topolino_runs):
    fri = m.parse_week(words_from_runs(topolino_runs), ref=THU)[date(2026, 12, 18)]
    assert [d.line for d in fri] == ["Mittags-Hit", "Veggie"]   # Raclette "Geschlossen"


def test_real_pdf_path_with_pdfplumber(topolino_runs):
    """Ganzer Weg: PDF-Bytes -> pdfplumber-Wörter -> Gerichte."""
    pdf = make_topolino_pdf(topolino_runs)
    week = m.parse_week(m.words_from_pdf(pdf), ref=THU)
    assert [d.name for d in week[THU]] == ["Lachsfilet", "Raclette", "Vegiteller, Spiegelei"]
    assert week[THU][0].price_chf == 13.90


def test_year_inference_across_new_year():
    assert m._infer_year(4, 1, date(2026, 12, 30)) == 2027
    assert m._infer_year(29, 12, date(2027, 1, 2)) == 2026


def test_garbage_pdf_raises():
    with pytest.raises(ValueError):
        m.parse_week([m.Word(10, 10, 16, "Hallo")], ref=THU)


def test_fetch_picks_pdf_containing_day(fake_web):
    get_text, get_bytes = fake_web
    dishes, url = m.fetch("https://x/topolino/info-menueplan", THU, get_text, get_bytes)
    assert url.endswith("menuplan-herdern.pdf") and len(dishes) == 3
    # Tag ausserhalb des PDFs -> leer, kein Fehler
    dishes, url = m.fetch("https://x/topolino/info-menueplan", date(2026, 12, 22), get_text, get_bytes)
    assert dishes == [] and url is None
