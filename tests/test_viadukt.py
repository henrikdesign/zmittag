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
