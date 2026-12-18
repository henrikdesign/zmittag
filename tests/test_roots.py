from datetime import date
from pathlib import Path

from zmittag.sources import roots

# Nachgebaut nach dem Text der Seite vom 18.12.2026 (Struktur angenähert, Inhalt wörtlich)
PAGE = (Path(__file__).parent / "fixtures" / "roots_kitchen_2026-12-18.html").read_text(encoding="utf-8")


def test_friday_dish_with_price_and_buffet():
    ds = roots.parse_day(PAGE, date(2026, 12, 18))
    assert ds[0].name == "Randen-Wellington" and ds[0].price_chf == 19.90 and ds[0].vegan
    assert "Gluten" in ds[0].allergens and "Allergene" not in ds[0].description
    assert ds[1].name == "Buffet" and ds[1].price_chf == 4.10 and ds[1].price_note == "pro 100 g"


def test_other_day_of_week_has_dish_but_no_price():
    ds = roots.parse_day(PAGE, date(2026, 12, 17))
    assert ds[0].name == "Pilz-Pastetli" and ds[0].price_chf is None


def test_other_week_gives_nothing():
    assert roots.parse_day(PAGE, date(2026, 12, 21)) == []
