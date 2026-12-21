"""Tagesseite bauen.

    python -m zmittag --site public            heute
    python -m zmittag --site public --date 2026-12-17

Für den Zeitplan (GitHub Actions):
    --window 11:00-13:00       nur in diesem Zeitfenster (Zürich) laufen
    --once-per-day URL         nicht laufen, wenn die Seite unter URL heute schon vom Tageslauf stammt
    --skip-if-today URL        nicht laufen, wenn die Seite unter URL schon das heutige Datum zeigt (Nachtlauf)

Umgebung: ZMITTAG_RUN = "schedule" | "night" | "manual" (wird in die Seite geschrieben).
Beendet sich mit 1, wenn keine einzige Quelle lesbar war (dann bleibt die alte Seite stehen).
"""
from __future__ import annotations

import argparse
import logging
import re
import sys
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import requests

from . import site, weather
from .collect import collect

UA = {"User-Agent": "Zmittag/1.0 (Nose AG interne Mittagsuebersicht)", "Accept": "*/*"}   # nur ASCII: «ü» im Header führte bei Lunchgate zu HTTP 500
TZ = ZoneInfo("Europe/Zurich")


def _get_text(url: str) -> str:
    r = requests.get(url, headers=UA, timeout=30)
    r.raise_for_status()
    # Ohne charset im Header nimmt requests ISO-8859-1 an (aus «ü» wird «Ã¼»); Websites sind heute UTF-8
    if "charset" not in r.headers.get("Content-Type", "").lower():
        r.encoding = "utf-8"
    return r.text


def _get_bytes(url: str) -> bytes:
    r = requests.get(url, headers=UA, timeout=30)
    r.raise_for_status()
    return r.content


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="zmittag", description="Tagesseite der Mittagsübersicht bauen")
    ap.add_argument("--site", default="public", help="Ordner für index.html (Standard: public)")
    ap.add_argument("--date", type=date.fromisoformat, default=None, help="anderes Datum, z. B. 2026-12-17")
    ap.add_argument("--window", help="Zeitfenster in Zürich, z. B. 11:00-13:00")
    ap.add_argument("--once-per-day", metavar="URL", help="nicht laufen, wenn die Seite heute schon vom Tageslauf stammt")
    ap.add_argument("--skip-if-today", metavar="URL", help="nicht laufen, wenn die Seite schon das heutige Datum zeigt")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    now = datetime.now(TZ)
    if a.window:
        lo, hi = (time.fromisoformat(x) for x in a.window.split("-"))
        if not (lo <= now.time() <= hi):
            logging.info("Ausserhalb %s (jetzt %s) – nichts zu tun.", a.window, now.strftime("%H:%M"))
            return 0
    if a.once_per_day and _already_ran_today(a.once_per_day, now.date()):
        logging.info("Heute schon gelaufen (%s) – nichts zu tun.", a.once_per_day)
        return 0
    if a.skip_if_today and _already_ran_today(a.skip_if_today, now.date(), any_run=True):
        logging.info("Seite zeigt schon heute – nichts zu tun.")
        return 0

    d = a.date or now.date()
    days = collect(d, _get_text, _get_bytes)
    for vd in days:
        if vd.error:
            logging.warning("%s: %s", vd.venue_name, vd.error)
    real = [vd for vd in days if vd.venue_id != "foodtrucks" and vd.open]
    if real and all(not vd.ok for vd in real):
        logging.error("Keine einzige Quelle lesbar – Seite wird nicht ersetzt. Netz oder Seiten prüfen.")
        return 1  # Lauf schlägt fehl -> GitHub meldet es per Mail
    path = site.write(days, d, a.site, weather=weather.fetch(d, _get_text))
    logging.info("Seite geschrieben: %s", path)
    return 0


def _already_ran_today(url: str, today: date, any_run: bool = False) -> bool:
    """Steht auf der veröffentlichten Seite schon das heutige Datum aus dem täglichen Lauf?
    Im Zweifel (Seite nicht erreichbar) lieber laufen."""
    try:
        page = _get_text(url)
    except Exception as e:  # noqa: BLE001
        logging.warning("Seite %s nicht lesbar (%s) – laufe trotzdem.", url, e)
        return False
    same_day = re.search(r'"date":\s*"%s"' % today.isoformat(), page) is not None
    return same_day and (any_run or re.search(r'"run":\s*"schedule"', page) is not None)


if __name__ == "__main__":
    sys.exit(main())
