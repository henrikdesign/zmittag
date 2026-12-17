"""Simulation: echte Quellen für ein Datum lesen, Karte und Seite bauen, nichts senden.

Gibt eine Übersicht pro Quelle aus und am Schluss die Seitendaten (gzip + base64)
zwischen Markierungen, damit sich die Seite ausserhalb nachbauen lässt.
"""
import base64
import gzip
import json
import logging
import os
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from zmittag import cards, site, weather  # noqa: E402
from zmittag.__main__ import _get_bytes, _get_text  # noqa: E402
from zmittag.collect import collect  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
raw = os.environ.get("SIM_DATE", "").strip()
today = datetime.now(ZoneInfo("Europe/Zurich")).date()
d = date.fromisoformat(raw) if raw else today + timedelta(days=1)
print(f"=== Simulation für {d:%A, %d.%m.%Y} ===")

days = collect(d, _get_text, _get_bytes, today=today)
print("\n--- Quellen ---")
for vd in days:
    state = "OK" if vd.ok else "FEHLER"
    print(f"{vd.venue_name:28} {state:6} offen={vd.open!s:5} Gerichte={len(vd.dishes):2}  {vd.hours or ''}")
    for x in vd.dishes[:8]:
        price = f"{x.price_chf:.2f}" if x.price_chf else ""; price += f" {x.price_note}" if x.price_note else ""
        print(f"    - [{x.line}] {x.name}  {price}  {'Bild' if x.image_url else ''}")
    if vd.note:
        print(f"    Hinweis: {vd.note}")
    if vd.error:
        print(f"    Fehler: {vd.error}")

wx = weather.fetch(d, _get_text)
print("\n--- Wetter 11–14 Uhr ---")
print(json.dumps(wx, ensure_ascii=False) if wx else "KEIN WETTER")

print("\n--- Teams-Karte ---")
for name, fn in cards.DESIGNS.items():
    msg = cards.teams_message(fn(days, weather=wx))
    size = len(json.dumps(msg, ensure_ascii=False).encode())
    print(f"{name:13} {size:6} Bytes  {'OK' if size <= cards.MAX_BYTES else 'ZU GROSS -> Rückfall auf kompakt'}")

data = site.build_data(days, d, weather=wx)
html = site.render(data)
print(f"\n--- Seite ---\n{len(data['places'])} Einträge, {sum(p['open'] for p in data['places'])} heute offen, HTML {len(html)//1024} KB")
blob = base64.b64encode(gzip.compress(json.dumps(data, ensure_ascii=False).encode())).decode()
print("SITE-DATA-BEGIN")
for i in range(0, len(blob), 1000):
    print(blob[i:i + 1000])
print("SITE-DATA-END")
