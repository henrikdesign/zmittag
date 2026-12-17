"""Fusswege ab Nose neu berechnen (OSRM-Profil "zu Fuss" auf OpenStreetMap-Daten).

    python -m zmittag.walks      -> gibt die WALK-Tabelle für config.py aus
Bitte sparsam nutzen (öffentlicher Server von FOSSGIS): nur wenn Lokale dazukommen.
"""
import json
import math

import requests

from .config import COORDS, FIXED, OFFICE_LATLNG, VENUES

URL = "https://routing.openstreetmap.de/routed-foot/table/v1/driving/{c}?sources=0&annotations=duration,distance"


def main() -> None:
    keys = [v.id for v in VENUES] + [f.name for f in FIXED]
    pts = [OFFICE_LATLNG] + [COORDS[k] for k in keys]
    c = ";".join(f"{lng},{lat}" for lat, lng in pts)
    j = requests.get(URL.format(c=c), timeout=60, headers={"User-Agent": "Zmittag/1.0"}).json()
    print("WALK = {")
    for k, d, m in zip(keys, j["durations"][0][1:], j["distances"][0][1:]):
        print(f"    {json.dumps(k, ensure_ascii=False)}: ({max(1, math.ceil(d / 60))}, {round(m)}),")
    print("}")


if __name__ == "__main__":
    main()
