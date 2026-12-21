from datetime import date

from conftest import FIX
from zmittag.sources import quartier5

PAGE = (FIX / "quartier5_box_2026-12-21.html").read_text(encoding="utf-8")


def test_parse_today():
    ds = quartier5.parse_today(PAGE)
    assert [(d.line, d.price_chf) for d in ds] == [("Vegi Plate", 25.9), ("Daily Plate", 26.9), ("Klassiker", 25.5), ("Klassiker", 28.5)]
    assert ds[1].name == "Tagliatelle mit Rindsfleisch und an einer Paprika Sauce"
    assert ds[1].included == "Kleiner Quartier5 Salat / Tagessuppe"
    assert ds[0].vegetarian is True and ds[1].vegetarian is None
    assert ds[2].description == "+ Raclette Käse CHF 4"
    assert "(200 g)" in ds[2].name and "( vegetarisch )" in ds[2].name
    assert ds[3].name == "Caesar Salat mit gegrilltem Poulet, knusprigem Speck, Parmesan Plättchen und hausgemachten Croutons"


def test_other_first_tab_is_skipped():
    assert quartier5.parse_today(PAGE.replace(">Heute<", ">Dienstag<")) == []


def test_fetch(fake_web):
    assert len(quartier5.fetch(date(2026, 12, 17), fake_web[0])) == 4


def test_dish_as_heading_layout():
    page = (FIX / "bigben_box_2026-12-21.html").read_text(encoding="utf-8")
    ds = quartier5.parse_today(page)
    assert [(d.name, d.price_chf, d.line) for d in ds] == [
        ("Spaghetti aglio e olio", 19.5, "Mittagsmenü"),
        ("Schweizer Schweins Cordon bleu mit Pommes frites oder Salat", 21.5, "Mittagsmenü"),
        ("Schweizer Rinds Entrecôte 200g", 35.5, "Mittagsmenü")]
    assert ds[0].description == "serviert mit Parmesan" and ds[0].included == ""
    assert ds[2].description == "mit hausgemachter Knoblauch-Kräuterbutter serviert mit Pommes frites oder Salat"
