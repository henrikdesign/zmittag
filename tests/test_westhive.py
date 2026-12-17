from datetime import date
from pathlib import Path

import pytest

from zmittag.sources import westhive

PAGE = (Path(__file__).parent / "fixtures" / "westhive_hardturm_2026-12-17.html").read_text(encoding="utf-8")


def test_today_and_weekly_specials():
    ds = westhive.parse_day(PAGE, date(2026, 12, 17))
    assert [d.name for d in ds] == ["Grilliertes Lachsfilet an Weissweinsauce, Pilawreis & Fenchel", "Gemüsecurry", "Avocado-Feta"]
    assert ds[0].price_chf == 20.90 and ds[0].line == "Tagesmenü"
    soup = ds[1]
    assert soup.is_soup and soup.price_chf == 7.00 and soup.price_note == "klein; gross 11.50"


def test_other_day_and_missing_day():
    assert westhive.parse_day(PAGE, date(2026, 12, 18))[0].price_chf == 19.90
    assert westhive.parse_day(PAGE, date(2026, 12, 21)) == []   # nächste Woche: nichts publiziert


def test_broken_page_raises():
    with pytest.raises(ValueError):
        westhive.parse_day("<html></html>", date(2026, 12, 17))
