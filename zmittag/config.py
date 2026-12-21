"""Konfiguration der Lokale. Öffnungszeiten und Ferien hier pflegen.

Stand der Angaben: 17.12.2026, geprüft auf
- zfv.ch/de/essen-gehen/bistro-tonino und .../gastronomie-im-toni-areal
- betriebsrestaurants-migros.ch/landingpages/topolino/info-menueplan
- zhdk.ch/campustoniareal/gastronomie
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, time
from typing import Optional

FOOD2050_BASE = "https://app.food2050.ch/de/zfv/zhdk~toni-areal"
MIGROS_TOPOLINO_PAGE = "https://www.betriebsrestaurants-migros.ch/landingpages/topolino/info-menueplan"
ZHDK_GASTRO_PAGE = "https://www.zhdk.ch/campustoniareal/gastronomie"

# Nose-Mitarbeitende zahlen den Preis "Externe" (dritte Preiskategorie bei food2050).
FOOD2050_PRICE_INDEX = 2


@dataclass
class Hours:
    # Wochentag 0=Mo … 4=Fr  ->  (von, bis); fehlt der Tag, ist geschlossen
    weekly: dict[int, tuple[time, time]]
    closed: list[tuple[date, date]] = field(default_factory=list)          # inkl. Grenzen
    special: list[tuple[date, date, dict[int, tuple[time, time]]]] = field(default_factory=list)

    def for_day(self, d: date) -> Optional[tuple[time, time]]:
        for a, b in self.closed:
            if a <= d <= b:
                return None
        for a, b, weekly in self.special:
            if a <= d <= b:
                return weekly.get(d.weekday())
        return self.weekly.get(d.weekday())


def _t(s: str) -> time:
    h, m = s.split(":")
    return time(int(h), int(m))


def _week(mo_do: str, fr: str) -> dict[int, tuple[time, time]]:
    a, b = mo_do.split("-")
    c, e = fr.split("-")
    w = {i: (_t(a), _t(b)) for i in range(4)}
    w[4] = (_t(c), _t(e))
    return w


HOURS = {
    # Mensa Molki: Mo–Fr 11:00–14:00 (Semester). Ferien erkennt der Sammler am leeren Menüplan.
    # ZFV: Betriebsferien Molki und Tonino 19.12.2026–3.1.2027 (zfv.ch, Gastronomie im Toni-Areal, 21.12.2026)
    "molki": Hours(weekly=_week("11:00-14:00", "11:00-14:00"), closed=[(date(2026, 12, 19), date(2027, 1, 3))]),
    # Bistro Tonino: Mo–Do 09–15, Fr 09–18; Betriebsferien 19.12.2026–03.01.2027.
    # Mittagsmenü wird für 11:30–14:00 angezeigt (Annahme, Bistro ist ganztags offen).
    "tonino": Hours(
        weekly=_week("09:00-15:00", "09:00-18:00"),
        closed=[(date(2026, 12, 19), date(2027, 1, 3))],
    ),
    # Topolino Restaurant: Mo–Do 11:00–14:00, Fr 11:00–13:30; 21.–31.12.2026 Mo–Fr 11:00–13:30.
    "topolino": Hours(
        weekly=_week("11:00-14:00", "11:00-13:30"),
        special=[(date(2026, 12, 21), date(2026, 12, 31), _week("11:00-13:30", "11:00-13:30"))],
    ),
    # Restaurant Viadukt: Mittagessen 11:30–14:30 (Angabe auf restaurant-viadukt.ch/mittag)
    # Viadukt: «Restaurant geschlossen 24. bis 27.12., 31.12. (ab 16 Uhr) bis 02.01.» (Banner auf restaurant-viadukt.ch, 21.12.2026)
    "viadukt": Hours(weekly=_week("11:30-14:30", "11:30-14:30"),
                     closed=[(date(2026, 12, 24), date(2026, 12, 27)), (date(2027, 1, 1), date(2027, 1, 2))]),
    # Westhive Kitchen Hardturm (neben Nose): warme Küche Mo–Fr 11:30–14:00 (westhive.com)
    "westhive": Hours(weekly=_week("11:30-14:00", "11:30-14:00")),
    # naanu: Mo–Fr 10.00–14.00 (naanu.ch), Betriebsferien 21.12.2026–3.1.2027; Mittagsmenü täglich auf der Startseite
    # Roots Kitchen (On Labs): Mo–Fr 11.30–14.00 (rootsandfriends.com), zu 21.–23.12.2026
    "roots": Hours(weekly=_week("11:30-14:00", "11:30-14:00"), closed=[(date(2026, 12, 21), date(2026, 12, 23))]),
    # Restaurant Markthalle im Viadukt: Mo–Sa ab 11:30 warme Küche bis 23:00 (zuerich.com); Mittagskarte täglich als PDF
    "markthalle": Hours(weekly={i: (_t("11:30"), _t("23:00")) for i in range(5)}),   # Sa Brunch, keine Mittagskarte
    # Quartier5: Mittag Mo–Fr 11:30–14:00 (quartier5.ch, 21.12.2026); Mittagsmenüs täglich in der Lunchgate-Menübox
    "quartier5": Hours(weekly=_week("11:30-14:00", "11:30-14:00")),
    # Big Ben Westside (Hardstrasse 234): Mittag Mo–Fr 11:00–14:00 (bigbenwestside.ch); 24.12. zu, 25.12. erst ab 17 Uhr
    # (Lunchgate-Profil, 21.12.2026); weitere Feiertagszeiten 21.12.–4.1. nur als Bild auf der Website
    "bigben": Hours(weekly=_week("11:00-14:00", "11:00-14:00"), closed=[(date(2026, 12, 24), date(2026, 12, 25))]),
    "naanu": Hours(weekly=_week("10:00-14:00", "10:00-14:00"), closed=[(date(2026, 12, 21), date(2027, 1, 3))]),
    # Foodtrucks vor dem Toni-Areal: werktags 11:30–13:30, nur während des Semesters.
    "foodtrucks": Hours(
        weekly=_week("11:30-13:30", "11:30-13:30"),
        # ZHdK-Semesterferien hier eintragen (Weihnachtspause vorsorglich):
        closed=[(date(2026, 12, 21), date(2027, 1, 3))],
    ),
}


OFFICE = "Hardturmstrasse 171, 8005 Zürich"   # Start für die Fussroute


def route_url(name: str, place_id: Optional[str]) -> str:
    """Google-Maps-Fussroute ab Büro (offizielles Maps-URLs-Format, kein API-Schlüssel nötig)."""
    from urllib.parse import quote
    u = (f"https://www.google.com/maps/dir/?api=1&origin={quote(OFFICE)}"
         f"&destination={quote(name + ', Zürich')}&travelmode=walking")
    return u + (f"&destination_place_id={place_id}" if place_id else "")


@dataclass
class Venue:
    id: str
    name: str
    short: str
    emoji: str
    place_id: Optional[str] = None   # Google Place ID für den Route-Link
    walk_min: Optional[int] = None
    url: str = ""                    # Website des Lokals   # Gehzeit ab Hardturmstrasse 171 – bitte selbst messen und eintragen
    address: str = ""                # Adresse als Routenziel, wenn keine Place ID bekannt ist

    @property
    def route(self) -> str:
        return route_url(f"{self.name}, {self.address}" if self.address and not self.place_id else self.name, self.place_id)


VENUES = [
    Venue("molki", "Mensa Molki (ZHdK)", "Molki", "", "ChIJv39sDBALkEcR7c4A9mf_4EA", url="https://www.zfv.ch/de/essen-gehen/gastronomie-im-toni-areal"),
    Venue("tonino", "Bistro Tonino", "Tonino", "", "ChIJtaRUREgKkEcRB4gR75Ei5uU", url="https://www.zfv.ch/de/essen-gehen/bistro-tonino"),
    Venue("topolino", "Migros Topolino", "Topolino", "", "ChIJ52NUNUgKkEcRTJagh3J3bLo", url="https://www.betriebsrestaurants-migros.ch/landingpages/topolino/info-menueplan"),
    Venue("viadukt", "Restaurant Viadukt", "Viadukt", "", "ChIJ83nLYxUKkEcRZjj6fpa85JQ", url="https://www.restaurant-viadukt.ch/"),
    Venue("westhive", "Westhive Kitchen", "Westhive", "", "ChIJZ8UC5loLkEcR72jSjfJkqXg", url="https://www.westhive.com/de/eat-drink/westhive-kitchen-zuerich-hardturm/"),
    Venue("roots", "Roots Kitchen", "Roots Kitchen", "", "ChIJf7Wo8NQLkEcRJDAvFiJsHSo", url="https://rootsandfriends.com/food/RootsKitchen"),
    Venue("markthalle", "Restaurant Markthalle", "Markthalle", "", "ChIJzfXvJGsKkEcRXdxK_k7BqT4", url="https://www.restaurant-markthalle.ch/essen-trinken/"),
    Venue("quartier5", "Quartier5", "Quartier5", "", "ChIJcU_qIQALkEcRrwhQ8Ss_Cw0", url="https://www.quartier5.ch/mittagsmenue"),
    Venue("bigben", "Big Ben Westside", "Big Ben", "", None, url="https://bigbenwestside.ch/", address="Hardstrasse 234"),
    Venue("naanu", "naanu", "naanu", "", "ChIJ0YuoUEgKkEcRpI39OaBrBYg", url="https://naanu.ch/"),
    Venue("foodtrucks", "Foodtrucks Toni-Areal", "Foodtrucks", "", url="https://www.zhdk.ch/campustoniareal/gastronomie"),
]
VENUE_BY_ID = {v.id: v for v in VENUES}


# --------------------------------------------------------------------------- "Immer da"
# Lokale mit fester Karte (kein Tagesmenü online). Erscheinen gruppiert und nur, wenn heute offen.
# Öffnungszeiten: Google-Einträge, Stand 17.12.2026 – bei Änderungen hier anpassen.
@dataclass
class Fixed:
    name: str
    group: str
    hint: str
    place_id: Optional[str]
    hours: Hours
    seats: bool = True        # False = nur Take-away / keine Sitzplätze
    changing: bool = False    # wechselnde Tageskarte, die nicht online steht
    url: str = ""             # Website des Lokals (für Karte/Tageskarte)

    @property
    def route(self) -> str:
        return route_url(self.name, self.place_id)


def _days(spec: str) -> dict[int, tuple[time, time]]:
    """'0-4 11:00-14:00' oder '0-6 11:00-22:00'."""
    rng, hrs = spec.split()
    a, b = (int(x) for x in rng.split("-"))
    f, t = hrs.split("-")
    return {i: (_t(f), _t(t)) for i in range(a, b + 1)}


GROUPS = {
    "burger": "Burger",
    "wurst": "Wurst",
    "asia": "Asiatisch",
    "italia": "Italienisch",
    "meze": "Mezze & Markt",
    "kantine": "Kantine & Buffet",
    "viadukt": "Markthalle im Viadukt",
    "andere": "Restaurants & Hotels",
    "puls5": "Puls 5",
    "mexiko": "Mexikanisch",
}
XMAS = (date(2026, 12, 21), date(2027, 1, 3))
FIXED = [
    Fixed("Bill's Burger", "burger", "Burger, Wraps", "ChIJI_buNg0LkEcRM9RyrkBUjKE",
          Hours(_days("0-4 11:00-14:00"), closed=[XMAS]), url="https://www.billsburger.ch/"),
    Fixed("Burgermeister", "burger", "Escher Wyss", "ChIJl_roH6ILkEcRlO0VYUmaVNc",
          Hours(_days("0-6 11:00-22:30"), closed=[(date(2026, 12, 24), date(2026, 12, 26))]),   # 24.–26.12. zu (Standortseite)
          url="https://burger-meister.ch/"),
    Fixed("Wurst & Moritz", "wurst", "Currywurst", "ChIJFWaUMkAKkEcRsn-E7jkauPE", Hours(_days("0-6 11:00-22:00")), url="https://www.wurstundmoritz.com/"),
    Fixed("Spoon Hardturm", "asia", "Thai", "ChIJfeIrE5wLkEcRmw2Y_GBO3Zs", Hours(_days("0-4 11:00-14:00")),
          url="https://www.spoonthaikitchen.ch/hardturm"),
    # Banh Mi: Betriebsferien über die Feiertage, «ab dem 11. Januar wieder für Euch da» (limmatladen.ch, 21.12.2026)
    Fixed("Banh Mi", "asia", "Vietnam, Limmatstr.", "ChIJxZuHJmsKkEcRA_DAbMyzTfc",
          Hours(_days("0-4 11:30-14:00"), closed=[(date(2026, 12, 21), date(2027, 1, 10))]), url="https://limmatladen.ch/"),
    Fixed("kaisin.", "asia", "Poke Bowls", "ChIJO4AORB0LkEcRnW8vk-9TTmI", Hours(_days("0-4 11:30-20:00")), url="https://kaisin.ch/"),
    # Ergänzt am 18.12.2026 (Hinweis von Henrik); Zeiten: Peking Garden und Bibim Shack laut zuri.net, Tacos Plaza laut eigener Website
    Fixed("Peking Garden", "asia", "Chinesisch, Buffet & Sushi-Laufband", "", Hours(_days("0-5 11:00-14:00")),
          url="https://www.peking-garden.ch/"),
    Fixed("Bibim Shack", "asia", "Koreanisch, Bibimbap", "", Hours(_days("0-4 11:00-14:00")),
          url="https://bibimshack.com/escherwyss"),
    Fixed("Tacos Plaza", "mexiko", "Tacos, Burritos", "",
          Hours({**_days("0-3 11:00-21:15"), **_days("4-5 11:00-22:15"), **_days("6-6 11:00-21:15")}),
          url="https://www.tacos-plaza-zuerich.ch/"),
    Fixed("Kitchen Republic", "asia", "Fusion, Sushi", "ChIJD3RIGEAKkEcR5sp9CoR-nEo",
          Hours(_days("0-6 11:00-22:00"), closed=[(date(2026, 12, 24), date(2026, 12, 25))]),   # 24./25.12. zu (Website)
          url="https://www.kitchen-republic.ch/de/zuerich-west"),
    Fixed("Antonio", "italia", "Pizza", "ChIJzb62DEYKkEcR5rMrCOUTefE", Hours(_days("0-4 11:30-14:00")),
          url="https://www.pizzeria-antonio.ch/"),
    Fixed("Ribelli", "italia", "im 25hours", "ChIJn1qbYEgKkEcR653mMljM7mE",
          # Lunch Mo–Fr «except public holidays» (25hours-hotels.com): Weihnachten und Neujahr ohne Mittag
          Hours(_days("0-6 12:00-23:00"), closed=[(date(2026, 12, 25), date(2026, 12, 25)), (date(2027, 1, 1), date(2027, 1, 1))]), url="https://25hours-hotels.com/en/restaurants-bars/zurich/ribelli"),
    Fixed("anne.", "meze", "türkische Mezze", "ChIJJ8vkfLALkEcRUinUWkZR7K4", Hours(_days("0-4 11:30-13:30")),
          url="http://www.anne-kueche.ch/"),  # leitet auf instagram.com/anne.kueche weiter
    Fixed("Gyoza Yokocho", "viadukt", "Gyoza, japanische Bowls", "ChIJvS9h_SILkEcRfmSZCS6ofNU", Hours(_days("0-5 11:00-19:30")), url="https://im-viadukt.ch/bogen/gyoza-yokocho"),
    Fixed("PUCI'S", "viadukt", "frische Pasta, Pizza al taglio", "ChIJcRmvGhYLkEcRhVHMN3MipVg", Hours(_days("0-5 09:00-20:00")), url="https://im-viadukt.ch/bogen/pasta-mercato"),
    Fixed("The Pie Shop", "viadukt", "Pies, Shepherd's Pie", "ChIJUdwPMmsKkEcRlbQlsX6VDmU", Hours(_days("0-5 09:00-20:00")), url="https://im-viadukt.ch/bogen/the-pie-shop"),
    Fixed("mi-tê", "viadukt", "vietnamesisch, Pho, Bowls", "ChIJkbDrVY4LkEcR97Rhe5GAK1o", Hours(_days("0-5 11:30-20:00")), url="https://im-viadukt.ch/bogen/mi-te"),
    Fixed("Mini Metzg", "viadukt", "Metzg, Tatar, Take-away", "ChIJu2mxYqoLkEcRxWjxqineY9g", Hours(_days("0-5 09:00-20:00")), seats=False, url="https://im-viadukt.ch/bogen/sudhang-mini-metzg"),
    Fixed("The Bagel Shop", "viadukt", "Sauerteig-Bagels", "ChIJBR6j8AQLkEcRTZSS5-lcQfo", Hours(_days("0-4 10:00-15:30")), url="https://im-viadukt.ch/bogen/the-bagel-shop"),
    # les halles: Küche mittags Mo–Fr 11:45–13:45; zu 24.–27.12.2026 und 31.12.2026–3.1.2027 (les-halles.ch)
    Fixed("les halles", "meze", "Moules & Frites, Tageskarte nicht online", "ChIJ__KkZD8KkEcRtFIpA8nkRbc",
          Hours(_days("0-4 11:45-13:45"), closed=[(date(2026, 12, 24), date(2026, 12, 27)), (date(2026, 12, 31), date(2027, 1, 3))]),
          changing=True, url="https://www.les-halles.ch/"),
    Fixed("Lunch 5", "kantine", "täglich neue Menüs, Salatbar", "ChIJi4RU80YKkEcRh9Gjomisv8U", Hours(_days("0-4 07:00-15:00")), url="https://www.lunch-5.ch/"),
    Fixed("Kantine Bom e Belli", "kantine", "täglich neue Menüs, nicht online", "ChIJo3J7mT8KkEcR8zeO07QoZyc", Hours(_days("0-4 11:30-14:00")),
          url="https://www.zuerich.com/de/besuchen/restaurants/restaurant-kantine"),
    Fixed("Salotto", "kantine", "Lunch-Café, Tagesmenü nicht online", "ChIJneRPrUgKkEcR9NRDJrOewEA",
          Hours(_days("0-4 10:00-15:00")), changing=True, url="https://salotto-zurich.com/"),
    Fixed("Himalaya Burger & Co.", "burger", "tibetische Burger, Momos", "ChIJ1di50y0LkEcRHGxa2sUQyGQ",
          Hours(_days("0-4 10:00-20:00")), url="https://www.himalaya-burger.com/"),
    Fixed("Route twenty-six", "andere", "Steakhouse, Lunch à la carte", "ChIJxXD7ZEgKkEcR1f3dtFZLpqo",
          Hours(_days("0-4 11:30-14:00") | _days("5-6 12:00-14:00")), url="https://www.routetwentysix.ch/en/our-menus"),
    # Puls 5, Giessereistrasse 18 – Lokale und Mittagszeiten laut puls5.ch/restaurants
    Fixed("Pizzeria Fortuna", "puls5", "Pizza, Pasta, Wochenmenü auf der Website", "ChIJlRgaGhILkEcRU8Z2JAqh3Gg",
          Hours(_days("0-4 11:00-14:00")), changing=True, url="https://www.restaurant-fortuna.ch/"),
    Fixed("Angkor", "puls5", "asiatisch: Kambodscha, Thai, Japan", "ChIJmXpx0UAKkEcRgXAl-W1ymbM",
          # Website am 18.12.2026: «vorübergehend wegen Umbau geschlossen», ohne Datum – Ende prüfen
          Hours(_days("0-4 11:30-14:00"), closed=[(date(2026, 12, 18), date(2027, 3, 31))]), url="http://www.restaurant-angkor.ch/"),
    Fixed("Marmar", "puls5", "orientalisch, Mezze", "ChIJPXRIP0ALkEcR3MkFNpdlZnU",
          Hours(_days("0-4 10:30-21:00")), url="https://www.mar-mar.ch/"),
    Fixed("La Penisola", "puls5", "Pizza, Piadine, Pasta – to go", "ChIJmXpx0UAKkEcRX6mqve1JEHE",
          Hours(_days("0-4 10:00-21:30") | _days("5-5 10:00-21:00")), seats=False, url="https://lapenisolapuls5.ch/"),  # Website, 18.12.2026
    Fixed("Noodle House", "puls5", "asiatische Nudeln, Lunch-Buffet", "ChIJ1aYCGKYLkEcRabDALtn2bbI",
          Hours(_days("0-4 11:30-15:00")), url="https://puls5.ch/restaurants"),
    Fixed("The Flave Of Zurich", "andere", "im Novotel, Burger, Brasato", "ChIJZVdqdVgLkEcROpYGNHNxQXA",
          Hours(_days("0-6 07:00-23:00")), url="https://www.zuerich.com/en/visit/restaurants/the-flave-of-zurich"),
    # Indian BBQ, Breitensteinstrasse 21 (Wipkingen, über die Limmat): Lunch Mo–Fr 11:30–14:00 (indian-bbq.ch, 21.12.2026)
    Fixed("Indian BBQ", "asia", "Indisch, Lunch-Buffet à discrétion", "",
          Hours(_days("0-4 11:30-14:00")), url="https://indian-bbq.ch/"),
    Fixed("Nooch Steinfels", "asia", "Asian Kitchen, Sushi", "ChIJyxjjDEAKkEcRpPZ0Vwvz-as",
          Hours(_days("0-5 11:00-23:00") | _days("6-6 12:00-22:00")), url="https://www.nooch.ch/de/zuerich-steinfels"),
]

# Foodtruck-Plan (ZHdK-Seite, Stand Dez. 2026). Wechselt selten -> von Hand pflegen.
FOODTRUCKS = {
    0: ["Deliz Asia", "Lobsang Momos", "Lucky's Thai Food"],
    1: ["Hungry Pita", "Old Aleppo", "Phill's BBQ", "Tenz Momo"],
    2: ["El Turpial (Arepas)", "Lamu Momo", "Lobsang Momos", "Oh my Greek"],
    3: ["Mundo del Gusto (Burger)", "Topden (Momos)", "Wesley's Kitchen (Bao, Katsu)"],
    4: ["Ada Lokma", "Deliz Asia", "Hungry Pita"],
}


# Was die Foodtrucks anbieten: Beschreibungen der ZHdK-Gastronomieseite (17.12.2026); Ada Lokma laut Falstaff,
# Oh my Greek laut eigener Speisekarte. Wird in der Liste statt "vor dem Toni-Areal" gezeigt.
FOODTRUCK_FOOD = {
    "Ada Lokma": "anatolische Spezialitäten",
    "Deliz Asia": "asiatische Küche",
    "El Turpial": "venezolanische Arepas",
    "Hungry Pita": "gefüllte Pita, Fusion Kitchen",
    "Lamu Momo": "tibetische Momos",
    "Lobsang Momos": "tibetische Momos",
    "Lucky's Thai Food": "Thai, wechselnder Wochenplan",
    "Mundo del Gusto": "Burger",
    "Oh my Greek": "Gyros, Pita, Souvlaki",
    "Old Aleppo": "syrisch: veganer Teller, Lamm-Meria",
    "Phill's BBQ": "BBQ: Pulled Pork, Brisket, Spareribs",
    "Tenz Momo": "tibetische Momos",
    "Topden": "Momos",
    "Wesley's Kitchen": "Bao, Katsu",
}


# Websites der Foodtrucks, wie die ZHdK-Gastronomieseite sie verlinkt (Stand 17.12.2026).
# Schlüssel = Name ohne Klammerzusatz, wie in FOODTRUCKS.
FOODTRUCK_URLS = {
    "Ada Lokma": "https://ada-lokma.ch/",
    "Deliz Asia": "https://deliz-asia.business.site/",
    "El Turpial": "https://www.elturpial.ch/",
    "Hungry Pita": "https://www.hungrypita.ch/",
    "Lamu Momo": "https://lamumomo.ch/",
    "Lobsang Momos": "https://lobsangmomos.ch/lobsangmomos/",
    "Lucky's Thai Food": "https://www.luckysthaifood.ch/",
    "Mundo del Gusto": "https://www.mundodelgusto.ch/",
    "Oh my Greek": "https://ohmygreek.ch/",
    "Old Aleppo": "https://old-aleppo.ch/",
    "Phill's BBQ": "https://www.phills.ch/",
    "Tenz Momo": "https://www.tenz.ch/",
    "Topden": "https://topden.ch/",
    "Wesley's Kitchen": "https://wesleys-kitchen.ch/",
}

# --------------------------------------------------------------------------- Karte
# Koordinaten (WGS84) aus den Google-Einträgen, Stand 17.12.2026. Schlüssel = Venue-ID oder Fixed-Name.
OFFICE_LATLNG = (47.3933464, 8.5110497)   # Nose AG, Hardturmstrasse 171
COORDS = {
    "molki": (47.3903918, 8.5115055), "tonino": (47.3901713, 8.5113302),
    "topolino": (47.3898615, 8.5087397), "viadukt": (47.3862236, 8.5221000),
    "foodtrucks": (47.3907696, 8.5122139),
    "Bill's Burger": (47.3929791, 8.5120730), "Burgermeister": (47.3900349, 8.5222682),
    "Wurst & Moritz": (47.3901512, 8.5223141), "Spoon Hardturm": (47.3909702, 8.5086244),
    "naanu": (47.3908333, 8.5091667), "Banh Mi": (47.3882916, 8.5259895),
    "kaisin.": (47.3876166, 8.5190889), "Kitchen Republic": (47.3889408, 8.5222619),
    "Antonio": (47.3929430, 8.5134789), "Ribelli": (47.3910551, 8.5098308),
    "anne.": (47.3889005, 8.5266568), "markthalle": (47.3875900, 8.5260717),
    "les halles": (47.3878294, 8.5186164), "Lunch 5": (47.3920150, 8.5150050),
    "roots": (47.3923227, 8.5103773), "Kantine Bom e Belli": (47.3867205, 8.5206275),
    "westhive": (47.3933493, 8.5121607),
    "Salotto": (47.393454, 8.511219), "quartier5": (47.3939462, 8.5130885), "bigben": (47.387345, 8.519208),   # Big Ben: Hardstrasse 234 (sygic/OSM)
    "Indian BBQ": (47.393128, 8.520988),   # Breitensteinstrasse 21 (Koordinaten aus local.ch/Tripadvisor)
    "Himalaya Burger & Co.": (47.3922255, 8.5126895), "Route twenty-six": (47.3904831, 8.5101754),
    "Pizzeria Fortuna": (47.3900822, 8.5178609), "Angkor": (47.3902801, 8.5173215),
    "Marmar": (47.3905012, 8.5174318), "La Penisola": (47.3909941, 8.51845), "Noodle House": (47.3903866, 8.5173856), "The Flave Of Zurich": (47.3891345, 8.5167546),
    "Nooch Steinfels": (47.3886254, 8.5212134),
    "Gyoza Yokocho": (47.3877458, 8.5266014), "PUCI'S": (47.3879200, 8.5265303),
    "The Pie Shop": (47.3877363, 8.5264440), "mi-tê": (47.3877458, 8.5262795),
    "Mini Metzg": (47.3876000, 8.5263500), "The Bagel Shop": (47.3870141, 8.5246761),
    # amtliches Gebäudeadressverzeichnis (geo.admin.ch), 18.12.2026
    "Peking Garden": (47.3933372, 8.5118790), "Bibim Shack": (47.3901978, 8.5225267),
    "Tacos Plaza": (47.3902168, 8.5230055),
}


# Fussweg-Tempo: 80 m pro Minute (4,8 km/h), ähnlich wie Karten-Apps rechnen.
WALK_M_PER_MIN = 80

# Eingang, wenn der Routenplaner sonst auf einem Hinterweg ankommt (Topolino: Eingang an der
# Pfingstweidstrasse statt Weg hinter dem Gebäude an den Gleisen).
ENTRANCE = {
    "topolino": (47.3904615, 8.5087397),
}

# Fusswege ab Nose: Weglänge in Metern vom OSRM-Routenplaner auf OpenStreetMap-Daten (Profil "zu Fuss",
# routing.openstreetmap.de), berechnet am 17.12.2026; Minuten = Meter / WALK_M_PER_MIN.
# Neu berechnen, wenn Lokale dazukommen:  python -m zmittag.walks
_WALK_M = {
    "molki": 436,
    "tonino": 485,
    "topolino": 480,
    "viadukt": 1534,
    "foodtrucks": 494,
    "Bill's Burger": 221,
    "Burgermeister": 1095,
    "Wurst & Moritz": 1083,
    "Spoon Hardturm": 393,
    "naanu": 452,
    "Banh Mi": 1406,
    "kaisin.": 1228,
    "Kitchen Republic": 1245,
    "Antonio": 240,
    "Ribelli": 397,
    "anne.": 1461,
    "markthalle": 1631,
    "Gyoza Yokocho": 1604,
    "PUCI'S": 1464,
    "The Pie Shop": 1615,
    "mi-tê": 1626,
    "Mini Metzg": 1532,
    "The Bagel Shop": 1613,
    "les halles": 1174,
    "Lunch 5": 486,
    "roots": 140,
    "Kantine Bom e Belli": 1380,
    "westhive": 128,
    "Salotto": 52, "quartier5": 229, "Indian BBQ": 1000,   # Indian BBQ geschätzt: Luftlinie 750 m, über den Ampèresteg; nicht per OSRM berechnet
    "bigben": 1200,   # Big Ben geschätzt (Luftlinie 910 m × 1.3), nicht per OSRM berechnet
    "Himalaya Burger & Co.": 288, "Route twenty-six": 463,
    "Pizzeria Fortuna": 844, "Angkor": 818, "Marmar": 800, "La Penisola": 763, "Noodle House": 813, "The Flave Of Zurich": 880, "Nooch Steinfels": 1272,
    "Peking Garden": 106, "Bibim Shack": 1090, "Tacos Plaza": 1086,   # OSRM, 18.12.2026
}
WALK = {k: (max(1, round(m / WALK_M_PER_MIN)), m) for k, m in _WALK_M.items()}


def maps_url(name: str, place_id: Optional[str]) -> str:
    """Google-Maps-Eintrag des Lokals (wenn es keine eigene Website gibt)."""
    from urllib.parse import quote
    u = "https://www.google.com/maps/search/?api=1&query=" + quote(name + ", Zürich")
    return u + ("&query_place_id=" + place_id if place_id else "")
