"""Ablauf: Quellen einsammeln, Fehler einzelner Quellen, Ferien, Kommandozeile."""
from datetime import date

import pytest

from zmittag import __main__ as app
from zmittag import site
from zmittag.collect import collect
from conftest import THU


@pytest.fixture
def days(fake_web):
    return collect(THU, *fake_web)


def test_collect_all_sources(days):
    by = {v.venue_id: v for v in days}
    assert [v.venue_id for v in days] == ["molki", "tonino", "topolino", "viadukt", "westhive", "markthalle", "quartier5", "bigben", "roots", "naanu", "foodtrucks"]
    assert all(v.ok for v in days), [v.error for v in days]
    assert len(by["molki"].dishes) == 4 and by["molki"].hours == "11:00–14:00"
    assert len(by["tonino"].dishes) == 4
    assert by["topolino"].source_url.endswith("menuplan-herdern.pdf")
    assert [d.name for d in by["foodtrucks"].dishes][0].startswith("Mundo del Gusto")
    rahm = [d for d in by["molki"].dishes if d.name == "Schweine Rahmschnitzel"][0]
    assert rahm.price_note == "pro 100 g"   # Gewichtspreis erkannt


def test_source_failure_is_isolated(fake_web):
    get_text, get_bytes = fake_web

    def broken(url):
        if "bistro-tonino" in url:
            raise IOError("Timeout")
        return get_text(url)

    days = collect(THU, broken, get_bytes)
    by = {v.venue_id: v for v in days}
    assert not by["tonino"].ok and by["molki"].ok and by["topolino"].ok
    ps = {p["id"]: p for p in site.build_data(days, THU)["places"]}
    assert ps["tonino"]["status"] == "Menü konnte heute nicht gelesen werden." and ps["molki"]["dishes"]


def test_tonino_holidays(fake_web):
    days = collect(date(2026, 12, 21), *fake_web)
    by = {v.venue_id: v for v in days}
    assert by["tonino"].open is False          # Betriebsferien 19.12.–3.1.
    assert by["topolino"].hours == "11:00–13:30"  # Sonderöffnungszeit
    assert by["foodtrucks"].open is False


def test_cli_builds_page(monkeypatch, fake_web, tmp_path):
    monkeypatch.setattr(app, "_get_text", fake_web[0])
    monkeypatch.setattr(app, "_get_bytes", fake_web[1])
    assert app.main(["--date", "2026-12-17", "--site", str(tmp_path)]) == 0
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "Donnerstag, 17. Dezember" in html and "/*ZMITTAG_" not in html


def test_weekend_still_builds_page(monkeypatch, fake_web, tmp_path):
    monkeypatch.setattr(app, "_get_text", fake_web[0]); monkeypatch.setattr(app, "_get_bytes", fake_web[1])
    assert app.main(["--date", "2026-12-19", "--site", str(tmp_path)]) == 0   # Samstag
    assert (tmp_path / "index.html").exists()


def test_all_sources_down_fails_loudly(monkeypatch, tmp_path):
    def down(url):
        raise IOError("offline")
    monkeypatch.setattr(app, "_get_text", down)
    monkeypatch.setattr(app, "_get_bytes", down)
    monkeypatch.setattr(app.weather, "PAUSE", 0)
    assert app.main(["--date", "2026-12-17", "--site", str(tmp_path)]) == 1
    assert not (tmp_path / "index.html").exists()   # alte Seite bleibt stehen


def test_fixed_places_respect_hours(fake_web):
    def open_on(d):
        return {p["name"] for p in site.build_data(collect(d, *fake_web), d)["places"] if p["kind"] == "fixed" and p["open"]}
    thu, mon, sat = open_on(THU), open_on(date(2026, 12, 21)), open_on(date(2026, 12, 19))
    assert "Bill's Burger" in thu and "Bill's Burger" not in mon   # 21.12.–3.1. zu
    assert "Wurst & Moritz" in mon
    assert "Spoon Hardturm" not in sat and "Burgermeister" in sat


def test_route_links_are_walking_routes_from_office():
    from zmittag.config import FIXED, VENUE_BY_ID
    for url in [f.route for f in FIXED] + [VENUE_BY_ID["molki"].route]:
        assert url.startswith("https://www.google.com/maps/dir/?api=1&origin=Hardturmstrasse%20171")
        assert "travelmode=walking" in url


def test_viadukt_not_used_for_another_week(fake_web):
    days = collect(date(2026, 12, 21), *fake_web, today=THU)
    vd = next(v for v in days if v.venue_id == "viadukt")
    assert vd.open is False and vd.dishes == [] and "Woche" in vd.note


def test_once_per_day_reads_live_page(monkeypatch):
    today = date(2026, 12, 18)
    monkeypatch.setattr(app, "_get_text", lambda url: '{"date": "2026-12-18", "run": "schedule"}')
    assert app._already_ran_today("u", today) is True
    monkeypatch.setattr(app, "_get_text", lambda url: '{"date": "2026-12-18", "run": "manual"}')
    assert app._already_ran_today("u", today) is False      # ein Test-Build ersetzt den Tageslauf nicht
    monkeypatch.setattr(app, "_get_text", lambda url: '{"date": "2026-12-17", "run": "schedule"}')
    assert app._already_ran_today("u", today) is False
    def boom(url): raise OSError("offline")
    monkeypatch.setattr(app, "_get_text", boom)
    assert app._already_ran_today("u", today) is False      # im Zweifel laufen
