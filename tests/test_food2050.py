from datetime import date

import pytest

from zmittag.sources import food2050 as f
from conftest import THU


def test_day_molki(molki_day_html):
    dishes = f.parse_day(f.rsc_payload_from_html(molki_day_html), THU)
    names = [d.name for d in dishes]
    assert names == ["Schlossberger Käsegnocchi", "Mafe", "Schweine Rahmschnitzel", "Kürbiscreme"]
    g = dishes[0]
    assert g.line == "Simply good"
    assert g.price_chf == 16.9                     # Preis "Externe"
    assert g.description.startswith("Karamellisierte Zwiebelsauce")
    assert g.image_url.startswith("https://storage.googleapis.com/dish-images-prod/")
    assert g.climate == "LOW"
    assert dishes[1].price_chf == 14.8
    assert dishes[3].is_soup and dishes[3].image_url is None


def test_day_tonino(tonino_day_html):
    dishes = f.parse_day(f.rsc_payload_from_html(tonino_day_html), THU)
    assert [d.line for d in dishes] == ["Pasta Uno", "Pasta Due", "Casa", "Pinsa"]
    assert dishes[0].name == "Casarecce" and dishes[0].price_chf == 16.5
    assert dishes[2].name == "Gnocchi alla Sorentina"
    assert dishes[0].balanced is True
    assert all(d.image_url for d in dishes)


def test_wrong_date_is_rejected(molki_day_html):
    with pytest.raises(ValueError, match="nicht"):
        f.parse_day(f.rsc_payload_from_html(molki_day_html), date(2026, 12, 18))


def test_structure_change_is_detected():
    with pytest.raises(ValueError, match="nicht gefunden"):
        f.parse_day(f.rsc_payload_from_html("<html>neu gebaut</html>"), THU)


def test_week_flags_resolve_references(molki_week_html):
    flags = f.parse_week_flags(f.rsc_payload_from_html(molki_week_html), THU)
    assert len(flags) == 4
    gnocchi = flags["https://app.food2050.ch/de/zfv/zhdk~toni-areal/mensa-molki/items/mittagsverpflegung~hauptspeisen~simply-good/2026-12-17"]
    assert gnocchi["vegetarian"] is True and gnocchi["vegan"] is None
    # Allergene kommen teils als Verweise auf Montag – müssen aufgelöst sein
    assert set(gnocchi["allergens"]) == {"cerealsContainingGluten", "eggs", "milk", "sulphites", "nuts"}
    mafe = [v for k, v in flags.items() if k.endswith("daily/2026-12-17")][0]
    assert mafe["vegan"] is True


def test_merge(molki_day_html, molki_week_html):
    dishes = f.parse_day(f.rsc_payload_from_html(molki_day_html), THU)
    f.merge(dishes, f.parse_week_flags(f.rsc_payload_from_html(molki_week_html), THU))
    by = {d.name: d for d in dishes}
    assert by["Mafe"].vegan and by["Mafe"].vegetarian
    assert by["Schlossberger Käsegnocchi"].vegetarian and not by["Schlossberger Käsegnocchi"].vegan
    assert by["Schweine Rahmschnitzel"].vegetarian is None


def test_urls():
    assert f.day_url("mensa-molki", THU).endswith("/mensa-molki/menu/day/mittagsverpflegung?date=2026-12-17")
    assert f.week_url("bistro-tonino", THU).endswith("week=51&year=2026")
    # Jahreswechsel: 1.1.2027 gehört zu ISO-Woche 53/2026
    assert "week=53&year=2026" in f.week_url("x", date(2027, 1, 1))
