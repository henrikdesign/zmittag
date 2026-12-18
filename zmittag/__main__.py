"""Aufruf:  python -m zmittag [--design kompakt|schaufenster|lust] [--date 2026-12-17] [--dry-run] [--out card.json]

Umgebungsvariablen:
  TEAMS_WEBHOOK_URL   URL des Teams-Workflows (Pflicht ausser bei --dry-run)
  ZMITTAG_DESIGN      Standard-Design (sonst "kompakt")
  ALERT_WEBHOOK_URL   optional: zweiter Webhook (z. B. Chat mit dir), bekommt Fehlermeldungen
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import requests

from . import cards, site, teams, weather
from .collect import collect

UA = {"User-Agent": "Zmittag/1.0 (Nose AG interne Mittagsübersicht)"}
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
    ap = argparse.ArgumentParser(prog="zmittag")
    ap.add_argument("--design", default=os.environ.get("ZMITTAG_DESIGN", "kompakt"), choices=cards.DESIGNS)
    ap.add_argument("--date", type=date.fromisoformat, default=None)
    ap.add_argument("--dry-run", action="store_true", help="nichts senden, Karte ausgeben")
    ap.add_argument("--out", help="Karte zusätzlich als JSON speichern")
    ap.add_argument("--site", help="interaktive Karten-Seite in diesen Ordner schreiben (index.html)")
    ap.add_argument("--no-post", action="store_true", help="nur Seite bauen, nichts in Teams posten")
    ap.add_argument("--only-at", help="nur senden, wenn es in Zürich gerade diese Stunde ist (z. B. 11) – für Sommer/Winterzeit")
    ap.add_argument("--window", help="Zeitfenster in Zürich, z. B. 11:00-13:00: nur darin laufen (GitHub startet geplante Läufe oft verspätet)")
    ap.add_argument("--skip-if-today", metavar="URL",
                    help="nicht laufen, wenn die Seite unter URL schon das heutige Datum zeigt (Nachtlauf)")
    ap.add_argument("--once-per-day", metavar="URL",
                    help="nicht laufen, wenn die Seite unter URL heute schon vom täglichen Lauf gebaut wurde")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    now = datetime.now(TZ)
    if a.only_at and now.hour != int(a.only_at):
        logging.info("Nicht %s Uhr in Zürich (jetzt %s) – nichts zu tun.", a.only_at, now.strftime("%H:%M"))
        return 0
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
    if d.weekday() >= 5:
        # Am Wochenende nur die Seite nachführen (zeigt, wer offen hat), nie in Teams posten
        logging.info("Wochenende – nur Seite, kein Post.")
        a.no_post = True

    days = collect(d, _get_text, _get_bytes)
    real = [vd for vd in days if vd.venue_id != "foodtrucks" and vd.open]
    if real and all(not vd.ok for vd in real):
        logging.error("Keine einzige Quelle lesbar – kein Post. Netz oder Seiten prüfen.")
        _alert_if_errors(days)
        return 1  # Lauf schlägt fehl -> GitHub meldet es dem Betreuer
    # Die Karten-Seite entsteht auch an Ferientagen (zeigt dann, wer offen hat) – nur nicht bei Totalausfall
    wx = weather.fetch(d, _get_text)
    if a.site:
        path = site.write(days, d, a.site, weather=wx)
        logging.info("Seite geschrieben: %s", path)

    # Nur Quellen mit Datum zählen: Viadukt zeigt immer "die Woche" und könnte in Ferien veraltet sein.
    dated = ("molki", "tonino", "topolino", "westhive", "naanu", "roots")
    if not any(vd.ok and vd.open and vd.dishes for vd in days if vd.venue_id in dated):
        logging.info("Alle Lokale geschlossen oder ohne Menü – kein Post (Ferien/Feiertag).")
        _alert_if_errors(days)
        return 0

    if a.no_post:
        return 0

    card = cards.DESIGNS[a.design](days, weather=wx)
    msg = cards.teams_message(card)
    size = len(json.dumps(msg, ensure_ascii=False).encode())
    if size > cards.MAX_BYTES:
        logging.warning("Karte ist %d Bytes gross – falle auf 'kompakt' zurück.", size)
        msg = cards.teams_message(cards.card_kompakt(days, weather=wx))

    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(msg, f, ensure_ascii=False, indent=2)
    if a.dry_run:
        print(json.dumps(msg, ensure_ascii=False, indent=2))
        return 0

    url = os.environ.get("TEAMS_WEBHOOK_URL")
    if not url:
        # Seite trotzdem veröffentlichen; nur der Teams-Post fällt weg
        logging.warning("TEAMS_WEBHOOK_URL fehlt – kein Teams-Post, nur die Seite.")
        return 0
    teams.post(url, msg)
    logging.info("Gepostet (%s, %d Bytes).", a.design, size)
    _alert_if_errors(days)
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


def _alert_if_errors(days) -> None:
    """Fehler nur an den Betreuer melden, nicht in den Kanal."""
    errs = [f"{vd.venue_name}: {vd.error}" for vd in days if vd.error]
    url = os.environ.get("ALERT_WEBHOOK_URL")
    if errs and url:
        try:
            teams.post(url, {"text": "Zmittag – Quelle nicht lesbar:\n\n" + "\n\n".join(errs)})
        except teams.TeamsError as e:
            logging.error("Alarm konnte nicht gesendet werden: %s", e)


if __name__ == "__main__":
    sys.exit(main())
