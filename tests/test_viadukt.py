from datetime import date

import pytest

from zmittag.sources import viadukt as v
from conftest import FIX, THU

PAGE = (FIX / "viadukt_mittag_kw51.html").read_text(encoding="utf-8")


def test_thursday():
    d = v.parse_day(PAGE, THU)
    assert [x.line for x in d] == ["Menü I", "Menü II", "Menü III", "Special"]
    assert d[0].name == "Weissweinrisotto" and d[0].description.startswith("mit Stracciatella")
    assert d[0].price_chf == 25.0 and d[0].included == "Suppe oder Salat"
    assert d[1].name == "Lasagne Bolognese (Rind, Schwein, CH)"
    assert d[2].vegan is True and "(VEGAN" not in d[2].name   # Klammer fehlt im Original – trotzdem erkannt
    assert d[3].price_chf == 39.0 and d[3].included == ""


def test_monday_has_salad_first_and_hyphens():
    d = v.parse_day(PAGE, date(2026, 12, 14))
    assert d[0].name == "Fregola-Sarda-Risotto" and d[0].included == "Salat oder Suppe"


def test_missing_day_is_empty_not_error():
    assert v.parse_day(PAGE, date(2026, 12, 15)) == []


def test_layout_change_raises():
    with pytest.raises(ValueError):
        v.parse_day("<html>neu</html>", THU)


def test_friday_stops_before_weekend_block():
    # Live-Seite 17.12.2026: nach "freitag" folgt der Block "samstag_sonntag" (mit Unterstrich)
    page = (
        '<main><div id="freitag" class="dailymenu"><div class="dailymenu-text"><p>SUPPE ODER SALAT INKLUSIVE</p>'
        '<p><strong>MENU I</strong><br>PACCHERI AN LACHS-RAHMSAUCE (CH)<br>CHF 27.00</p>'
        '<p><strong>VIADUKT SPECIAL</strong><br>SCHWEINSKOTELETT (CH) MIT CAFÉ DE PARIS<br>CHF 39.00</p></div></div>'
        '<div id="samstag_sonntag" class="dailymenu"><div class="dailymenu-text"><p>SUPPE ODER SALAT INKLUSIVE</p>'
        '<p><strong>MENU I</strong><br>RACLETTEKÄSE AUF QUETSCHKARTOFFELN<br>CHF 26.00</p></div></div></main>')
    d = v.parse_day(page, date(2026, 12, 18))
    assert [x.line for x in d] == ["Menü I", "Special"]
    assert not any("Raclette" in x.name for x in d)


def test_placeholder_page_is_loaded_again():
    from zmittag.sources import retry
    retry.PAUSE = 0
    pages = iter(["<html><title>One moment, please...</title></html>", PAGE])
    d = v.fetch(THU, lambda url: next(pages))
    assert [x.line for x in d] == ["Menü I", "Menü II", "Menü III", "Special"]
