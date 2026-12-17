"""Gemeinsames Datenmodell: jede Quelle liefert eine VenueDay-Liste."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from typing import Optional


@dataclass
class Dish:
    name: str                      # z. B. "Schlossberger Käsegnocchi"
    line: str = ""                 # Menülinie, z. B. "Simply good", "Pasta Uno", "Veggie"
    description: str = ""          # Beilagen / Zutaten
    price_chf: Optional[float] = None   # Preis für Nose-Mitarbeitende (= "Externe")
    price_note: str = ""           # z. B. "pro 100 g"
    image_url: Optional[str] = None
    vegetarian: Optional[bool] = None
    vegan: Optional[bool] = None
    climate: Optional[str] = None  # "LOW" | "MEDIUM" | "HIGH" (food2050)
    balanced: Optional[bool] = None
    origin: str = ""               # z. B. "Fisch: Zucht | Norwegen"
    included: str = ""             # z. B. "Menüsalat oder Suppe"
    allergens: list[str] = field(default_factory=list)
    detail_url: Optional[str] = None

    @property
    def is_soup(self) -> bool:
        return "suppe" in self.line.lower()

    @property
    def has_meat(self) -> Optional[bool]:
        """Grobe Schätzung, wenn die Quelle nichts sagt: Fleisch-/Fischwörter im Text."""
        if self.vegetarian is not None:
            return not self.vegetarian
        if self.origin:
            return True
        text = f"{self.name} {self.description}".lower()
        if re.search(r"gemüse(schnitzel|wurst)|vegi|vegan|planted|tofu", text):
            return False
        return True if MEAT_RE.search(text) else None


MEAT_RE = re.compile(
    r"rind|schwein|kalb|poulet|huhn|hühn|truten|lamm|lachs|fisch|forelle|zander|thon|crevette|"
    r"wurst|speck|schinken|ente\b|canard|reh|hirsch|bolognese|kotelett|schnitzel|geschnetzel|"
    r"hackbraten|meatball|beef|chicken|pork|salsiccia|prosciutto|bratwurst|leber")


@dataclass
class VenueDay:
    venue_id: str
    venue_name: str
    day: date
    dishes: list[Dish] = field(default_factory=list)
    open: bool = True
    hours: str = ""                # Öffnungszeit am Mittag, z. B. "11:00–14:00"
    note: str = ""                 # Hinweis, z. B. "nicht alle Menüs in jedem Restaurant"
    source_url: str = ""           # Link für "Ganzes Menü"
    error: Optional[str] = None    # gesetzt, wenn die Quelle nicht gelesen werden konnte

    @property
    def ok(self) -> bool:
        return self.error is None
