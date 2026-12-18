import json
from datetime import date

import pytest

from zmittag import __main__ as app
from zmittag import cards
from zmittag.collect import collect
from conftest import THU

# Elemente/Actions, die Adaptive Cards 1.4 kennt und Teams-Workflows rendern
ALLOWED = {"AdaptiveCard", "TextBlock", "Image", "ImageSet", "Container", "ColumnSet", "Column",
           "FactSet", "Action.OpenUrl"}


def walk(node, path="card"):
    if isinstance(node, dict):
        if "type" in node:
            yield node, path
        for k, v in node.items():
            yield from walk(v, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk(v, f"{path}[{i}]")


def check_card(card):
    assert card["type"] == "AdaptiveCard" and card["version"] == "1.4"
    for el, path in walk(card):
        t = el["type"]
        assert t in ALLOWED, f"{path}: {t} nicht erlaubt"
        if t == "TextBlock":
            assert isinstance(el["text"], str) and el["text"].strip(), f"{path}: leerer Text"
        if t == "Image":
            assert el["url"].startswith("https://"), f"{path}: Bild-URL {el['url']}"
        if t == "Column":
            assert el["items"], f"{path}: leere Spalte"
        if t == "Action.OpenUrl":
            assert el["url"].startswith("https://")
        if t == "FactSet":
            assert all(f["title"] and f["value"] for f in el["facts"])
    size = len(json.dumps(cards.teams_message(card), ensure_ascii=False).encode())
    assert size < cards.MAX_BYTES, f"Karte zu gross: {size} Bytes"
    return size


@pytest.fixture
def days(fake_web):
    return collect(THU, *fake_web)


def test_collect_all_sources(days):
    by = {v.venue_id: v for v in days}
    assert [v.venue_id for v in days] == ["molki", "tonino", "topolino", "viadukt", "westhive", "naanu", "foodtrucks"]
    assert all(v.ok for v in days), [v.error for v in days]
    assert len(by["molki"].dishes) == 4 and by["molki"].hours == "11:00–14:00"
    assert len(by["tonino"].dishes) == 4
    assert by["topolino"].source_url.endswith("menuplan-herdern.pdf")
    assert [d.name for d in by["foodtrucks"].dishes][0].startswith("Mundo del Gusto")
    # Gewichtspreis erkannt
    rahm = [d for d in by["molki"].dishes if d.name == "Schweine Rahmschnitzel"][0]
    assert rahm.price_note == "pro 100 g"


@pytest.mark.parametrize("design", list(cards.DESIGNS))
def test_designs_are_valid(days, design):
    card = cards.DESIGNS[design](days)
    size = check_card(card)
    text = json.dumps(card, ensure_ascii=False)
    for must in ("Käsegnocchi", "Casarecce", "Lachsfilet", "Weissweinrisotto", "Donnerstag, 17. Dezember",
                 "Immer da", "Bill's Burger", "Wurst & Moritz", "Banh Mi", "naanu", "Spoon Hardturm"):
        assert must in text, f"{design}: {must} fehlt"
    print(design, size, "Bytes")


def test_lust_groups(days):
    card = cards.card_lust(days)
    groups = {}
    for c in card["body"]:
        if c["type"] == "Container":
            title = c["items"][0]["text"]
            groups[title] = json.dumps(c["items"][1:], ensure_ascii=False)
    groups.pop("**Immer da** – feste Karte, heute offen (Name antippen = Fussweg ab Nose)", None)
    assert list(groups) == ["**Vegi & vegan**", "**Pasta & Pinsa**", "**Fleisch & Fisch**",
                            "**Weitere Menüs**", "**Suppen**"]
    assert "Mafe" in groups["**Vegi & vegan**"] and "Vegiteller" in groups["**Vegi & vegan**"]
    assert "Casarecce" in groups["**Pasta & Pinsa**"]
    assert "Lachsfilet" in groups["**Fleisch & Fisch**"] and "Raclette" in groups["**Fleisch & Fisch**"]
    assert "Kürbiscreme" in groups["**Suppen**"]


def test_source_failure_is_isolated(fake_web):
    get_text, get_bytes = fake_web

    def broken(url):
        if "bistro-tonino" in url:
            raise IOError("Timeout")
        return get_text(url)

    days = collect(THU, broken, get_bytes)
    by = {v.venue_id: v for v in days}
    assert not by["tonino"].ok and by["molki"].ok and by["topolino"].ok
    for design in cards.DESIGNS:
        check_card(cards.DESIGNS[design](days))
    assert "nicht gelesen werden" in json.dumps(cards.card_kompakt(days), ensure_ascii=False)


def test_tonino_holidays(fake_web):
    days = collect(date(2026, 12, 21), *fake_web)
    by = {v.venue_id: v for v in days}
    assert by["tonino"].open is False          # Betriebsferien 19.12.–3.1.
    assert by["topolino"].hours == "11:00–13:30"  # Sonderöffnungszeit
    assert by["foodtrucks"].open is False


def test_no_post_when_everything_closed(monkeypatch, fake_web):
    get_text, get_bytes = fake_web
    monkeypatch.setattr(app, "_get_text", get_text)
    monkeypatch.setattr(app, "_get_bytes", get_bytes)
    posted = []
    monkeypatch.setattr(app.teams, "post", lambda url, msg: posted.append(msg))
    monkeypatch.setenv("TEAMS_WEBHOOK_URL", "https://example.invalid/hook")
    # 28.12.: Tonino Ferien, Molki ohne Plan (Fixture passt nicht), Topolino ohne PDF
    assert app.main(["--date", "2026-12-28"]) == 0
    assert posted == []
    # Normaler Tag -> genau ein Post
    assert app.main(["--date", "2026-12-17", "--design", "lust"]) == 0
    assert len(posted) == 1 and posted[0]["type"] == "message"


def test_all_sources_down_fails_loudly(monkeypatch):
    def down(url):
        raise IOError("offline")
    monkeypatch.setattr(app, "_get_text", down)
    monkeypatch.setattr(app, "_get_bytes", down)
    posted = []
    monkeypatch.setattr(app.teams, "post", lambda url, msg: posted.append(msg))
    monkeypatch.setenv("TEAMS_WEBHOOK_URL", "https://example.invalid/hook")
    assert app.main(["--date", "2026-12-17"]) == 1
    assert posted == []


def test_weekend_builds_page_but_never_posts(monkeypatch, fake_web, tmp_path):
    from zmittag import teams
    posted = []
    monkeypatch.setattr(teams, "post", lambda *a: posted.append(1))
    monkeypatch.setenv("TEAMS_WEBHOOK_URL", "https://example.invalid/hook")
    monkeypatch.setattr(app, "_get_text", fake_web[0]); monkeypatch.setattr(app, "_get_bytes", fake_web[1])
    assert app.main(["--date", "2026-12-19", "--site", str(tmp_path)]) == 0   # Samstag
    assert (tmp_path / "index.html").exists() and posted == []


def test_teams_post_retries(monkeypatch):
    from zmittag import teams

    class R:
        def __init__(self, code):
            self.status_code, self.text = code, ""

    seq = [R(502), R(202)]
    monkeypatch.setattr(teams.requests, "post", lambda *a, **k: seq.pop(0))
    monkeypatch.setattr(teams.time, "sleep", lambda s: None)
    assert teams.post("https://x", {"text": "hi"}) == 202

    monkeypatch.setattr(teams.requests, "post", lambda *a, **k: R(400))
    with pytest.raises(teams.TeamsError):
        teams.post("https://x", {"text": "hi"})


def test_lust_puts_unknown_dishes_aside(days):
    card = cards.card_lust(days)
    groups = {c["items"][0]["text"]: json.dumps(c["items"][1:], ensure_ascii=False)
              for c in card["body"] if c["type"] == "Container" and c["items"][0]["text"].startswith("**")}
    assert "Lasagne Bolognese" in groups["**Fleisch & Fisch**"]           # Fleischwort erkannt
    assert "Gerösteter Romanesco" in groups["**Vegi & vegan**"]           # (VEGAN)
    assert "Weissweinrisotto" in groups["**Weitere Menüs**"]               # unbekannt -> nicht falsch zuordnen


def test_fixed_block_respects_hours():
    from datetime import date
    thu = json.dumps(cards.fixed_block(date(2026, 12, 17)), ensure_ascii=False)
    assert "Bill's Burger" in thu and "Roots Kitchen" in thu
    mon = json.dumps(cards.fixed_block(date(2026, 12, 21)), ensure_ascii=False)
    assert "Bill's Burger" not in mon and "Roots Kitchen" not in mon   # 21.–23.12. zu
    assert "Wurst & Moritz" in mon
    sat = json.dumps(cards.fixed_block(date(2026, 12, 19)), ensure_ascii=False)
    assert "Spoon" not in sat and "Burgermeister" in sat


def test_route_links_are_walking_routes_from_office():
    from zmittag.config import FIXED, VENUE_BY_ID
    for url in [f.route for f in FIXED] + [VENUE_BY_ID["molki"].route]:
        assert url.startswith("https://www.google.com/maps/dir/?api=1&origin=Hardturmstrasse%20171")
        assert "travelmode=walking" in url


def test_viadukt_not_used_for_another_week(fake_web):
    from datetime import date
    days = collect(date(2026, 12, 21), *fake_web, today=THU)
    vd = next(v for v in days if v.venue_id == "viadukt")
    assert vd.open is False and vd.dishes == [] and "Woche" in vd.note


def test_once_per_day_reads_live_page(monkeypatch):
    from datetime import date
    from zmittag import __main__ as m
    today = date(2026, 12, 18)
    monkeypatch.setattr(m, "_get_text", lambda url: '{"date": "2026-12-18", "run": "schedule"}')
    assert m._already_ran_today("u", today) is True
    monkeypatch.setattr(m, "_get_text", lambda url: '{"date": "2026-12-18", "run": "manual"}')
    assert m._already_ran_today("u", today) is False      # ein Test-Build ersetzt den Tageslauf nicht
    monkeypatch.setattr(m, "_get_text", lambda url: '{"date": "2026-12-17", "run": "schedule"}')
    assert m._already_ran_today("u", today) is False
    def boom(url): raise OSError("offline")
    monkeypatch.setattr(m, "_get_text", boom)
    assert m._already_ran_today("u", today) is False      # im Zweifel laufen
