"""Erzeugt die Vorschau-Daten (cards.js) aus den echten Testdaten vom 17.12.2026.

Bilder: In der Vorschau zeigen relative Pfade auf img/*.jpg (claude.ai-Seiten dürfen keine
fremden Bilder laden). In Teams stehen die Original-URLs von food2050 in der Karte.
"""
import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import conftest as c  # noqa: E402
from zmittag import cards  # noqa: E402
from zmittag.collect import collect  # noqa: E402

IMG = {  # Teil der Bild-URL -> lokale Datei
    "cmxg9bckf03uv": "kaesegnocchi", "cmxg9bdjt19sm": "mafe", "cmxg9bew803vq": "rahmschnitzel",
    "cmxiu0i3i01nz": "casarecce", "cmxiu042r0ymc": "maccheroncelli", "a7ec161c": "gnocchi",
    "cmxiu0oht0ynl": "pinsa",
}

pages = {
    "mensa-molki/menu/day": c.rsc_html("37:I[1]\n" + c.fixture_text("molki_day_2026-12-17.rsc")),
    "mensa-molki/menu/week": c.rsc_html(c.fixture_text("molki_week_51_trimmed.rsc")),
    "bistro-tonino/menu/day": c.rsc_html(c.fixture_text("tonino_day_2026-12-17.rsc")),
    "topolino/info-menueplan": c.TOPOLINO_PAGE_HTML,
    "restaurant-viadukt.ch/mittag": (ROOT / "tests/fixtures/viadukt_mittag_kw51.html").read_text(encoding="utf-8"),
    "westhive-kitchen-zuerich-hardturm": (ROOT / "tests/fixtures/westhive_hardturm_2026-12-17.html").read_text(encoding="utf-8"),
}
pdf = c.make_topolino_pdf(json.loads((ROOT / "tests/fixtures/topolino_kw51_runs.json").read_text()))


def get_text(u):
    for k, v in pages.items():
        if k in u:
            return v
    raise IOError(u)


def get_bytes(u):
    if "herdern" in u:
        return pdf
    raise IOError(u)


days = collect(c.THU, get_text, get_bytes)
# Tonino: im Wochenplan vom 17.12. sind alle vier Gerichte als vegetarisch markiert
for x in days[1].dishes:
    x.vegetarian = True

out = {}
for name, fn in cards.DESIGNS.items():
    card = fn(days)
    size = len(json.dumps(cards.teams_message(card), ensure_ascii=False).encode())
    prev = json.loads(json.dumps(card, ensure_ascii=False))

    def swap(n):
        if isinstance(n, dict):
            if n.get("type") == "Image" and "url" in n:
                for k, f in IMG.items():
                    if k in n["url"]:
                        n["url"] = f"img/{f}.jpg"
            for v in n.values():
                swap(v)
        elif isinstance(n, list):
            for v in n:
                swap(v)

    swap(prev)
    out[name] = {"card": prev, "bytes": size}
    (HERE / f"card_{name}.json").write_text(json.dumps(cards.teams_message(card), ensure_ascii=False, indent=1))

(HERE / "cards.js").write_text("window.CARDS=" + json.dumps(out, ensure_ascii=False) + ";")
print({k: v["bytes"] for k, v in out.items()})
