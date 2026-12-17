"""Erzeugt die interaktive Karte mit den echten Testdaten vom 17.12.2026 (für die Vorschau)."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(HERE)]

from build import days, IMG  # noqa: E402  (gleiche Testdaten wie die Karten-Vorschau)
from zmittag import site, weather  # noqa: E402
import conftest as c  # noqa: E402

# Wetter 17.12.2026, 11–14 Uhr (Open-Meteo, abgerufen 13:50): bedeckt, 3.9–6.1 °C, 0 % Regen
WX = weather.summarize({"hourly": {
    "time": ["2026-12-17T11:00", "2026-12-17T12:00", "2026-12-17T13:00", "2026-12-17T14:00"],
    "temperature_2m": [3.9, 5.4, 5.5, 6.1], "precipitation_probability": [0, 0, 0, 0],
    "precipitation": [0, 0, 0, 0], "weather_code": [3, 3, 3, 3]}})


def local_img(u):
    if not u:
        return None
    for k, f in IMG.items():
        if k in u:
            return f"img/{f}.jpg"
    return u


out = Path(sys.argv[1] if len(sys.argv) > 1 else HERE / "karte")
out.mkdir(parents=True, exist_ok=True)
data = site.build_data(days, c.THU, image=local_img, weather=WX)
(out / "index.html").write_text(site.render(data), encoding="utf-8")
if "--rain" in sys.argv:
    wet = dict(WX, icon="rain", text="Regen", prob=80, mm=2.1,
               warn="Über Mittag Regen erwartet (80 % Wahrscheinlichkeit) – Schirm mitnehmen oder ein nahes Lokal wählen.")
    (out / "regen.html").write_text(site.render(site.build_data(days, c.THU, image=local_img, weather=wet)), encoding="utf-8")
print(out, WX)
