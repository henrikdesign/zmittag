"""Wetter über Mittag (11–14 Uhr) für Zürich-West von Open-Meteo (frei, ohne Schlüssel)."""
from __future__ import annotations

import json
import logging
import time
from datetime import date
from typing import Callable, Optional

PAUSE = 3.0  # Sekunden zwischen Versuchen (Tests setzen 0)

URL = ("https://api.open-meteo.com/v1/forecast?latitude=47.3933&longitude=8.5110"
       "&hourly=temperature_2m,precipitation_probability,precipitation,weather_code"
       "&timezone=Europe%2FZurich&start_date={d}&end_date={d}")

# WMO-Wettercodes -> (Symbol, Text)
def classify(code: int) -> tuple[str, str]:
    if code in (0, 1):
        return "sun", "sonnig"
    if code == 2:
        return "partly", "teils bewölkt"
    if code == 3:
        return "cloud", "bedeckt"
    if code in (45, 48):
        return "fog", "Nebel"
    if code in (71, 73, 75, 77, 85, 86):
        return "snow", "Schnee"
    if code in (95, 96, 99):
        return "storm", "Gewitter"
    if 51 <= code <= 67 or 80 <= code <= 82:
        return "rain", "Regen"
    return "cloud", "bewölkt"


def summarize(payload: dict) -> Optional[dict]:
    h = payload.get("hourly") or {}
    rows = [(t[11:16], *vals) for t, *vals in zip(h.get("time", []), h.get("temperature_2m", []),
            h.get("precipitation_probability", []), h.get("precipitation", []), h.get("weather_code", []))
            if "11:00" <= t[11:16] <= "14:00"]
    if not rows:
        return None
    temps = [r[1] for r in rows if r[1] is not None]
    prob = max((r[2] or 0) for r in rows)
    mm = round(sum((r[3] or 0) for r in rows), 1)
    worst = max((r[4] or 0) for r in rows)
    icon, text = classify(worst)
    if icon in ("rain", "snow") and prob < 20 and mm < 0.1:
        icon, text = "cloud", "bewölkt"   # Regencode ohne Menge und ohne Wahrscheinlichkeit: kein Regensymbol
    what = "Schnee" if icon == "snow" else "Regen"
    wet = icon in ("rain", "storm", "snow")
    # Warnen nur mit Zahlen dahinter: ein Regensymbol mit 0 % und 0 mm ist kein Grund für einen Schirm
    if prob >= 50 or mm >= 0.3:
        warn = f"Über Mittag {what} erwartet ({prob} % Wahrscheinlichkeit) – Schirm mitnehmen oder ein nahes Lokal wählen."
    elif wet and prob >= 20:
        warn = f"Über Mittag {what} möglich ({prob} % Wahrscheinlichkeit) – vielleicht einen Schirm mitnehmen."
    else:
        warn = None
    return {"icon": icon, "text": text, "tmin": round(min(temps)), "tmax": round(max(temps)),
            "prob": prob, "mm": mm, "warn": warn, "source": "Open-Meteo"}


def fetch(d: date, get_text: Callable[[str], str]) -> Optional[dict]:
    for attempt in range(3):
        try:
            wx = summarize(json.loads(get_text(URL.format(d=d.isoformat()))))
            if wx is None:
                logging.warning("Wetter: Antwort ohne Stunden 11–14 Uhr")
            return wx
        except Exception as e:  # noqa: BLE001 – Wetter ist Zusatz, aber sichtbar protokollieren
            logging.warning("Wetter (Versuch %d): %s: %s", attempt + 1, type(e).__name__, str(e)[:300])
            time.sleep(PAUSE * (attempt + 1))
    return None
