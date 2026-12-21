"""Sammelt alle Lokale für einen Tag, robust gegen Ausfälle einzelner Quellen."""
from __future__ import annotations

import logging
from datetime import date
from typing import Callable, Optional

from . import config
from .config import HOURS, VENUE_BY_ID
from .models import Dish, VenueDay
from .sources import food2050, markthalle, migros, naanu, quartier5, roots, viadukt, westhive

log = logging.getLogger("zmittag")


def _hours_str(venue_id: str, d: date) -> tuple[bool, str]:
    h = HOURS[venue_id].for_day(d)
    if h is None:
        return False, ""
    return True, f"{h[0]:%H:%M}–{h[1]:%H:%M}"


def _post_food2050(dishes: list[Dish]) -> list[Dish]:
    for x in dishes:
        # "Your Choice" & Co. werden nach Gewicht verkauft (Preise um CHF 3).
        if x.price_chf is not None and x.price_chf < 4.5 and not x.is_soup:
            x.price_note = "pro 100 g"
    return dishes


def collect(d: date, get_text: Callable[[str], str], get_bytes: Callable[[str], bytes],
            today: Optional[date] = None) -> list[VenueDay]:
    """today: nur für Simulationen. Die Viadukt-Seite zeigt immer die laufende Woche –
    für ein Datum in einer anderen Woche wird sie deshalb nicht verwendet."""
    out: list[VenueDay] = []

    for vid, outlet in (("molki", "mensa-molki"), ("tonino", "bistro-tonino")):
        v = VENUE_BY_ID[vid]
        is_open, hours = _hours_str(vid, d)
        vd = VenueDay(vid, v.name, d, open=is_open, hours=hours,
                      source_url=food2050.day_url(outlet, d))
        if is_open:
            try:
                vd.dishes = _post_food2050(food2050.fetch(outlet, d, get_text))
                if not vd.dishes:
                    vd.open = False
                    vd.note = "Heute kein Menü publiziert."
            except Exception as e:  # noqa: BLE001 – ein Ausfall darf die anderen Lokale nicht verhindern
                vd.error = f"{type(e).__name__}: {e}"
        out.append(vd)

    v = VENUE_BY_ID["topolino"]
    is_open, hours = _hours_str("topolino", d)
    vd = VenueDay("topolino", v.name, d, open=is_open, hours=hours,
                  source_url=config.MIGROS_TOPOLINO_PAGE,
                  note="Migros-Wochenplan; einzelne Menüs können abweichen.")
    if is_open:
        try:
            dishes, pdf = migros.fetch(config.MIGROS_TOPOLINO_PAGE, d, get_text, get_bytes)
            vd.dishes = dishes
            if pdf:
                vd.source_url = pdf
            if not dishes:
                vd.open = False
                vd.note = "Heute kein Menü publiziert."
                log.warning("topolino: kein PDF enthält %s", d)
        except Exception as e:  # noqa: BLE001
            vd.error = f"{type(e).__name__}: {e}"
    out.append(vd)

    v = VENUE_BY_ID["viadukt"]
    is_open, hours = _hours_str("viadukt", d)
    vd = VenueDay("viadukt", v.name, d, open=is_open, hours=hours, source_url=viadukt.URL,
                  note="Viadukt-Seite nennt kein Datum – zeigt die laufende Woche.")
    if is_open and today and d.isocalendar()[:2] != today.isocalendar()[:2]:
        vd.open = False
        vd.note = "Wochenkarte erscheint erst in der Woche selbst."
    elif is_open:
        try:
            vd.dishes = viadukt.fetch(d, get_text)
            if not vd.dishes:
                vd.open = False
                vd.note = "Heute kein Menü publiziert."
        except Exception as e:  # noqa: BLE001
            vd.error = f"{type(e).__name__}: {e}"
    out.append(vd)

    v = VENUE_BY_ID["westhive"]
    is_open, hours = _hours_str("westhive", d)
    vd = VenueDay("westhive", v.name, d, open=is_open, hours=hours, source_url=westhive.URL)
    if is_open:
        try:
            vd.dishes = westhive.fetch(d, get_text)
            if not vd.dishes:
                vd.open = False
                vd.note = "Heute kein Menü publiziert."
        except Exception as e:  # noqa: BLE001
            vd.error = f"{type(e).__name__}: {e}"
    out.append(vd)

    v = VENUE_BY_ID["markthalle"]
    is_open, hours = _hours_str("markthalle", d)
    vd = VenueDay("markthalle", v.name, d, open=is_open, hours=hours, source_url=markthalle.PAGE,
                  note="Tagesgerichte und Wochengerichte laut Mittagskarte; abends à la carte.")
    if is_open and today and d != today:
        vd.note = "Mittagskarte erscheint erst am Tag selbst – Karte auf der Website."
    elif is_open:
        try:
            vd.dishes = markthalle.fetch(d, get_bytes)
            if not vd.dishes:      # offen, aber keine Mittagskarte für heute (z. B. Samstag: Brunch)
                vd.note = "Heute keine Mittagskarte publiziert – Karte auf der Website."
        except Exception as e:  # noqa: BLE001 – das Lokal ist trotzdem offen (à la carte), nur ohne Tagesgerichte
            vd.error = f"{type(e).__name__}: {e}"
            vd.note = "Mittagskarte heute nicht lesbar – Karte auf der Website."
    out.append(vd)

    # Lokale mit Lunchgate-Menübox: (ID, Seite mit dem Menü, Hinweis)
    for vid, gid, page, note in (("quartier5", 10847, quartier5.PAGE, "Mittagsmenüs laut Lunchgate; Salat oder Tagessuppe inbegriffen."),
                                 ("bigben", 956, "https://bigbenwestside.ch/", "Mittagsmenüs laut Lunchgate.")):
      v = VENUE_BY_ID[vid]
      is_open, hours = _hours_str(vid, d)
      vd = VenueDay(vid, v.name, d, open=is_open, hours=hours, source_url=page, note=note)
      if is_open and today and d != today:
        vd.note = "Mittagsmenüs erscheinen erst am Tag selbst – Karte auf der Website."
      elif is_open:
        try:
            vd.dishes = quartier5.fetch(d, get_text, gid)
            if not vd.dishes:
                vd.note = "Heute keine Mittagsmenüs publiziert – Karte auf der Website."
        except Exception as e:  # noqa: BLE001
            vd.error = f"{type(e).__name__}: {e}"
            vd.note = "Mittagsmenüs heute nicht lesbar – Karte auf der Website."
      out.append(vd)

    v = VENUE_BY_ID["roots"]
    is_open, hours = _hours_str("roots", d)
    vd = VenueDay("roots", v.name, d, open=is_open, hours=hours, source_url=roots.URL)
    if is_open:
        try:
            vd.dishes = roots.fetch(d, get_text)
            if not vd.dishes:
                vd.note = "Wochenmenü für heute noch nicht publiziert."
        except Exception as e:  # noqa: BLE001
            vd.error = f"{type(e).__name__}: {e}"
    out.append(vd)

    v = VENUE_BY_ID["naanu"]
    is_open, hours = _hours_str("naanu", d)
    vd = VenueDay("naanu", v.name, d, open=is_open, hours=hours, source_url=naanu.URL)
    if is_open:
        try:
            vd.dishes = naanu.fetch(d, get_text)
            if not vd.dishes:      # offen, aber (noch) kein Mittagsmenü – à la carte gibt es trotzdem
                vd.note = "Mittagsmenü noch nicht publiziert – Karte auf der Website."
        except Exception as e:  # noqa: BLE001
            vd.error = f"{type(e).__name__}: {e}"
    out.append(vd)

    v = VENUE_BY_ID["foodtrucks"]
    is_open, hours = _hours_str("foodtrucks", d)
    trucks = config.FOODTRUCKS.get(d.weekday(), []) if is_open else []
    out.append(VenueDay("foodtrucks", v.name, d, open=bool(trucks), hours=hours,
                        dishes=[Dish(name=t, line="Foodtruck") for t in trucks],
                        source_url=config.ZHDK_GASTRO_PAGE,
                        note="Nur während des Semesters."))

    for vd in out:
        if vd.error:
            log.warning("%s: %s", vd.venue_id, vd.error)
    return out
