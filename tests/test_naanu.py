from datetime import date
from pathlib import Path

from zmittag.sources import naanu

# Nachgebaut nach dem Text der Startseite vom 18.12.2026 (Struktur angenähert, Inhalt wörtlich)
PAGE = (Path(__file__).parent / "fixtures" / "naanu_home_2026-12-18.html").read_text(encoding="utf-8")


def test_reads_todays_lunch_menu():
    ds = naanu.parse_day(PAGE, date(2026, 12, 18))
    assert [d.name for d in ds] == ["Rind Chattinadu", "Poulet Tikka Masala", "Paneer Makhni", "Tofu Madras Curry", "Dhal Bhat Tarkari"]
    assert [d.price_chf for d in ds] == [24.0, 22.5, 22.5, 19.5, 17.5]
    assert ds[2].vegetarian and not ds[2].vegan and ds[3].vegan
    assert "enthält" not in ds[1].description and ds[0].description.startswith("Rindfleischwürfel")


def test_other_weekday_gives_nothing():
    assert naanu.parse_day(PAGE, date(2026, 12, 17)) == []
