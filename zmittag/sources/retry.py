"""Einmal neu laden, wenn eine Seite statt des Inhalts eine Warteseite liefert.

Beobachtet in der Simulation vom 17.12.2026: Nach mehreren Abrufen kurz hintereinander
lieferten Viadukt und Westhive eine Schutzseite ("One moment, please...") statt der Karte.
"""
from __future__ import annotations

import logging
import re
import time
from typing import Callable

PAUSE = 20.0  # Sekunden vor dem zweiten Versuch (Tests setzen 0)


def title(page: str) -> str:
    t = re.search(r"<title>(.*?)</title>", page, re.S | re.I)
    return t.group(1).strip()[:80] if t else "–"


def get(url: str, get_text: Callable[[str], str], marker: str) -> str:
    page = get_text(url)
    if marker in page:
        return page
    logging.warning("%s: Inhalt fehlt (Titel: %s) – neuer Versuch in %.0f s", url, title(page), PAUSE)
    time.sleep(PAUSE)
    return get_text(url)
