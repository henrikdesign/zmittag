"""Kleine Textbausteine für die Seite: deutsches Datum und Preise."""
from __future__ import annotations

from datetime import date

from .models import Dish

WD = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
MO = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
      "September", "Oktober", "November", "Dezember"]


def de_date(d: date) -> str:
    """«Donnerstag, 17. Dezember»"""
    return f"{WD[d.weekday()]}, {d.day}. {MO[d.month - 1]}"


def chf(x: Dish) -> str:
    """Preis als Text, Gewichtspreise mit «/ 100 g»."""
    if x.price_chf is None:
        return ""
    s = f"{x.price_chf:.2f}"
    return f"{s} / 100 g" if x.price_note == "pro 100 g" else s
