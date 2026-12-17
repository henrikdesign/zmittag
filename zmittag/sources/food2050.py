"""Adapter für food2050 (ZFV): Mensa Molki und Bistro Tonino.

food2050 ist eine Next.js-App. Die Menüdaten stecken serverseitig gerendert im HTML
als React-Server-Components-Payload (self.__next_f.push([1,"..."])). Wir lesen
- die Tageskarte  (…/menu/day/mittagsverpflegung?date=YYYY-MM-DD): Name, Beschreibung, Preise, Foto, Klima
- den Wochenplan (…/menu/week/mittagsverpflegung?week=W&year=Y): vegan/vegetarisch, Allergene
und führen beides über detailUrl zusammen.
"""
from __future__ import annotations

import json
import re
from datetime import date
from typing import Any, Callable, Optional

from ..config import FOOD2050_BASE, FOOD2050_PRICE_INDEX
from ..models import Dish

PUSH_RE = re.compile(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)')
LINE_RE = re.compile(r"^([0-9a-f]+):(.*)$", re.S)


def day_url(outlet: str, d: date) -> str:
    return f"{FOOD2050_BASE}/{outlet}/menu/day/mittagsverpflegung?date={d.isoformat()}"


def week_url(outlet: str, d: date) -> str:
    y, w, _ = d.isocalendar()
    return f"{FOOD2050_BASE}/{outlet}/menu/week/mittagsverpflegung?week={w}&year={y}"


# ---------------------------------------------------------------- RSC-Payload lesen
def rsc_payload_from_html(html: str) -> str:
    """Setzt die Flight-Chunks aus dem HTML zu einem Text zusammen."""
    return "".join(json.loads(m.group(1)) for m in PUSH_RE.finditer(html))


def parse_rsc_lines(payload: str) -> dict[str, Any]:
    """Zeilen "id:JSON" -> {id: geparstes JSON}. Nicht-JSON-Zeilen (Imports, Text) werden übersprungen."""
    out: dict[str, Any] = {}
    for raw in payload.split("\n"):
        m = LINE_RE.match(raw.strip())
        if not m:
            continue
        body = m.group(2)
        if not body or body[0] not in "[{":
            continue
        try:
            out[m.group(1)] = json.loads(body)
        except json.JSONDecodeError:
            continue
    return out


def _walk(node: Any, token: str) -> Any:
    if isinstance(node, list):
        if token == "props" and len(node) >= 4 and node[0] == "$":
            return node[3]
        return node[int(token)]
    return node[token]


def make_resolver(lines: dict[str, Any]) -> Callable[[Any], Any]:
    """Löst Verweise wie "$25:props:card:channels:0:…" auf (React dedupliziert gleiche Objekte)."""
    ref_re = re.compile(r"^\$([0-9a-f]+):(.+)$")

    def resolve(v: Any, depth: int = 0) -> Any:
        if depth > 20:
            return v
        if isinstance(v, str):
            m = ref_re.match(v)
            if m and m.group(1) in lines:
                node = lines[m.group(1)]
                try:
                    for tok in m.group(2).split(":"):
                        node = resolve(_walk(node, tok), depth + 1)
                    return node
                except (KeyError, IndexError, ValueError, TypeError):
                    return None
        return v

    return resolve


def _find_props(lines: dict[str, Any], key: str) -> Optional[dict]:
    """Sucht das Element, dessen props den Schlüssel `key` enthalten."""
    for node in lines.values():
        if isinstance(node, list) and len(node) >= 4 and node[0] == "$" and isinstance(node[3], dict):
            if key in node[3]:
                return node[3]
    return None


# ---------------------------------------------------------------- Tageskarte
def _price(prices: list, resolve) -> Optional[float]:
    prices = [resolve(p) for p in (prices or [])]
    prices = [p for p in prices if isinstance(p, dict) and p.get("amount") is not None]
    if not prices:
        return None
    p = prices[min(FOOD2050_PRICE_INDEX, len(prices) - 1)]
    try:
        return float(p["amount"])
    except (TypeError, ValueError):
        return None


def _nice(name: str) -> str:
    """'SCHLOSSBERGER KÄSEGNOCCHI' -> 'Schlossberger Käsegnocchi'."""
    if name and name.isupper():
        small = {"alla", "al", "di", "con", "e", "mit", "und", "an"}
        words = name.lower().split()
        return " ".join(w if (i and w in small) else w[:1].upper() + w[1:] for i, w in enumerate(words))
    return name


def parse_day(payload: str, d: date) -> list[Dish]:
    lines = parse_rsc_lines(payload)
    resolve = make_resolver(lines)
    props = _find_props(lines, "card")
    if props is None:
        raise ValueError("food2050: Tageskarte nicht gefunden (Seitenstruktur geändert?)")
    if not str(props.get("dateLocal", "")).startswith(d.isoformat()):
        raise ValueError(f"food2050: Tageskarte ist für {props.get('dateLocal')}, nicht {d}")

    dishes: list[Dish] = []

    def visit(group: dict, line_name: str):
        group = resolve(group)
        ch = resolve(group.get("channel")) or {}
        name = ch.get("name") or line_name
        for item in group.get("items") or []:
            item = resolve(item)
            served = resolve(item.get("served")) or {}
            stats = resolve(served.get("stats")) or {}
            climate = (resolve(stats.get("legacyClimateImpact")) or {}).get("rating")
            health = (resolve(stats.get("legacyHealthRating")) or {}).get("isBalanced")
            dishes.append(Dish(
                name=_nice(item.get("displayName") or ""),
                line=name,
                description=served.get("description") or "",
                price_chf=_price(item.get("prices"), resolve),
                image_url=served.get("imageUrl"),
                climate=climate,
                balanced=health,
                detail_url=item.get("detailUrl"),
            ))
        for child in group.get("children") or []:
            visit(child, name)

    card = resolve(props["card"]) or {}
    for ch in card.get("channels") or []:
        visit(ch, "")
    for item in card.get("items") or []:
        visit({"items": [item]}, "")
    return [x for x in dishes if x.name]


# ---------------------------------------------------------------- Wochenplan (Diät-Infos)
def parse_week_flags(payload: str, d: date) -> dict[str, dict]:
    """detailUrl -> {vegan, vegetarian, allergens} für den Tag d."""
    lines = parse_rsc_lines(payload)
    resolve = make_resolver(lines)
    props = _find_props(lines, "outlet")
    if props is None:
        return {}
    try:
        week = props["outlet"]["menuChannel"]["calendar"]["week"]
    except (KeyError, TypeError):
        return {}
    out: dict[str, dict] = {}
    for day in week.get("daily") or []:
        day = resolve(day)
        if not str((resolve(day.get("from")) or {}).get("dateLocal", "")).startswith(d.isoformat()):
            continue
        for item in day.get("menuItems") or []:
            item = resolve(item)
            served = resolve(item.get("served")) or {}
            allergens = []
            for a in served.get("allergens") or []:
                a = resolve(a)
                if isinstance(a, dict) and a.get("externalId"):
                    allergens.append(a["externalId"])
            out[item.get("detailUrl")] = {
                "vegan": served.get("isVegan"),
                "vegetarian": served.get("isVegetarian"),
                "allergens": allergens,
            }
    return out


def merge(dishes: list[Dish], flags: dict[str, dict]) -> list[Dish]:
    for x in dishes:
        f = flags.get(x.detail_url or "")
        if not f:
            continue
        x.vegan = bool(f["vegan"]) if f["vegan"] is not None else None
        x.vegetarian = bool(f["vegetarian"]) if f["vegetarian"] is not None else (True if x.vegan else None)
        x.allergens = f["allergens"]
    return dishes


# ---------------------------------------------------------------- Abruf
def fetch(outlet: str, d: date, get: Callable[[str], str]) -> list[Dish]:
    """`get(url) -> html`. Diät-Infos sind optional: fehlt der Wochenplan, gibt es trotzdem das Menü."""
    dishes = parse_day(rsc_payload_from_html(get(day_url(outlet, d))), d)
    try:
        flags = parse_week_flags(rsc_payload_from_html(get(week_url(outlet, d))), d)
        merge(dishes, flags)
    except Exception:  # noqa: BLE001 – Wochenplan ist nur Zusatz
        pass
    return dishes
