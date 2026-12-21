import json
import re

from zmittag import site, weather
from zmittag.collect import collect
from conftest import THU


def _wx(codes, probs, mm=None):
    t = ["2026-12-17T%02d:00" % h for h in (10, 11, 12, 13, 14, 15)]
    return {"hourly": {"time": t, "temperature_2m": [1, 4, 5, 5.5, 6, 6], "precipitation_probability": probs,
                       "precipitation": mm or [0] * 6, "weather_code": codes}}


def test_weather_dry_and_rain():
    dry = weather.summarize(_wx([45, 3, 3, 3, 3, 3], [0] * 6))
    assert dry["icon"] == "cloud" and dry["warn"] is None and (dry["tmin"], dry["tmax"]) == (4, 6)
    wet = weather.summarize(_wx([3, 3, 61, 63, 61, 3], [10, 30, 70, 80, 60, 20], [0, 0, .4, 1.1, .3, 0]))
    assert wet["icon"] == "rain" and wet["prob"] == 80 and "Regen" in wet["warn"]
    # nur Wahrscheinlichkeit hoch, Code noch bewölkt -> trotzdem warnen
    assert weather.summarize(_wx([3] * 6, [0, 55, 55, 0, 0, 0]))["warn"]
    assert weather.fetch(THU, lambda u: (_ for _ in ()).throw(IOError("offline"))) is None


def test_site_data_and_html(fake_web):
    days = collect(THU, *fake_web)
    data = site.build_data(days, THU, weather=weather.summarize(_wx([3] * 6, [0] * 6)))
    ps = {p["id"]: p for p in data["places"]}
    from zmittag.config import FIXED, VENUES
    assert len(ps) == (len(VENUES) - 1) + 3 + len(FIXED)   # Lokale mit Tagesmenü, 3 Foodtrucks (Donnerstag), feste Karten
    wh = ps["westhive"]
    assert wh["kind"] == "daily" and wh["dishes"][0]["price"].startswith("20.90") and wh["walk"] == 2
    bills = ps["fx-bills-burger"]
    assert len(bills["dishes"]) > 20 and bills["priceMin"] == 10.90 and bills["typPrice"] == 17.9 and bills["source"].startswith("https://www.billsburger.ch")
    assert ps["truck-mundo-del-gusto"]["seats"] is False and ps["fx-mini-metzg"]["seats"] is False and ps["fx-salotto"]["changing"]
    assert ps["molki"]["priceMin"] == 14.8 and ps["molki"]["walk"] == 5 and ps["molki"]["meters"] == 436
    assert ps["fx-bills-burger"]["walk"] == 3 and ps["fx-bills-burger"]["open"]
    assert ps["topolino"]["priceMin"] == 12.5
    html = site.render(data)
    m = re.search(r"window\.ZMITTAG = (\{.*?\});\n</script>", html, re.S)
    blob = json.loads(m.group(1))
    assert blob["day"]["weather"]["text"] == "bedeckt"
    assert blob["map"]["enc"].count("\n") > 400            # Strassenkarte eingebettet
    assert "Hardturmstrasse" in blob["map"]["enc"]
    assert "</script" not in m.group(1)                     # kein Ausbruch aus dem Script-Tag


def test_site_escapes_hostile_text(fake_web):
    days = collect(THU, *fake_web)
    days[0].dishes[0].name = "</script><script>alert(1)</script>"
    html = site.render(site.build_data(days, THU))
    assert "<script>alert(1)" not in html


def test_every_place_has_routed_walk_time():
    from zmittag.config import COORDS, FIXED, VENUES, WALK
    keys = [v.id for v in VENUES] + [f.name for f in FIXED]
    assert set(keys) == set(WALK), set(keys) ^ set(WALK)
    assert all(k in COORDS for k in keys)


def test_page_has_spin_wheel_next_to_weather(tmp_path):
    html = site.render({"date": "2026-12-17", "dateLabel": "", "places": []})
    side = html[html.index('<div class="top">'):html.index('<div class="warn"')]
    assert 'id="spinbtn"' in side and 'id="wx"' in side
    for c in ("#e30003", "#e48420", "#7100cb", "#e400e4", "#bc00d7", "#64dbe4", "#e4de00", "#d0c597"):
        assert c in html


def test_every_place_has_a_web_link(fake_web):
    ps = site.build_data(collect(THU, *fake_web), THU)["places"]
    assert all(p["web"].startswith("http") for p in ps)
    by = {p["id"]: p for p in ps}
    assert by["fx-bills-burger"]["web"] == "https://www.billsburger.ch/" and not by["fx-bills-burger"]["webMaps"]


def test_no_emojis_anywhere(fake_web):
    import re
    pat = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]")
    for f in ("index.html", "style.css", "app.js"):
        assert not pat.search((site.WEB / f).read_text(encoding="utf-8")), f

def test_foodtrucks_are_separate_places(fake_web):
    from zmittag import site
    data = site.build_data(collect(THU, *fake_web), THU)
    trucks = [p for p in data["places"] if p["kind"] == "trucks"]
    assert [p["id"] for p in trucks] == ["truck-mundo-del-gusto", "truck-topden", "truck-wesley-s-kitchen"]
    assert trucks[0]["name"] == "Mundo del Gusto" and trucks[0]["hint"] == "Burger"
    assert not any(p["id"] == "foodtrucks" for p in data["places"])
    assert len({(p["lat"], p["lng"]) for p in trucks}) == 1


def test_foodtrucks_link_their_own_website(fake_web):
    from zmittag import site
    ps = {p["id"]: p for p in site.build_data(collect(THU, *fake_web), THU)["places"]}
    assert ps["truck-topden"]["web"] == "https://topden.ch/" and ps["truck-topden"]["webMaps"] is False
    assert ps["truck-wesley-s-kitchen"]["web"] == "https://wesleys-kitchen.ch/"


def test_rain_code_without_numbers_is_not_a_warning():
    # Simulation 14.12.2026: Regencode, aber 0 % und 0 mm -> kein Regensymbol, keine Warnung
    w = weather.summarize(_wx([3, 51, 3, 3, 3, 3], [0] * 6))
    assert w["icon"] == "cloud" and w["warn"] is None


def test_rain_possible_vs_expected():
    maybe = weather.summarize(_wx([61] * 6, [31] * 6))
    assert maybe["icon"] == "rain" and "möglich" in maybe["warn"]
    sure = weather.summarize(_wx([61] * 6, [80] * 6, [0.5] * 6))
    assert "erwartet" in sure["warn"]


def test_typical_price_ignores_snacks_and_prefers_lunch():
    from zmittag import site
    menus = site.load_menus()
    tp = site._price_stats(site._fixed_prices(site._menu_dishes(menus["Tacos Plaza"])))
    assert tp["priceMin"] == 15.5 and tp["typPrice"] == 18.5      # Nachos/Chips zählen nicht
    kr = site._fixed_prices(site._menu_dishes(menus["Kitchen Republic"]))
    assert len(kr) == 8                                             # «Lunch-Menüs (mit Getränk)» zählt mit
    assert site._price_stats([24.0, 22.5, 22.5, 19.5, 17.5])["typPrice"] == 22.5


def test_foodtruck_gets_its_own_menu_and_price():
    from zmittag import site
    places = [{"id": "foodtrucks", "name": "Foodtrucks", "dishes": [{"name": "Phill's BBQ"}], "note": ""}]
    t = site._split_trucks(places)[0]
    assert t["typPrice"] == 14.0 and t["priceMax"] == 22.0 and t["source"] == "https://www.phills.ch/"
