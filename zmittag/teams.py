"""Versand an Teams über einen Workflows-Webhook (Nachfolger der alten Office-365-Connectors)."""
from __future__ import annotations

import json
import time

import requests


class TeamsError(RuntimeError):
    pass


def post(webhook_url: str, message: dict, retries: int = 3, timeout: int = 20) -> int:
    body = json.dumps(message, ensure_ascii=False).encode("utf-8")
    last = None
    for attempt in range(retries):
        try:
            r = requests.post(webhook_url, data=body, timeout=timeout,
                              headers={"Content-Type": "application/json; charset=utf-8"})
            # Workflows antworten mit 202 Accepted, ältere Endpunkte mit 200
            if r.status_code in (200, 202):
                return r.status_code
            last = f"HTTP {r.status_code}: {r.text[:300]}"
            if 400 <= r.status_code < 500 and r.status_code != 429:
                break  # Payload-Fehler – Wiederholen bringt nichts
        except requests.RequestException as e:
            last = str(e)
        time.sleep(2 ** attempt)
    raise TeamsError(last or "unbekannter Fehler")
