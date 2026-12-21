from datetime import date

from zmittag.sources import markthalle

# Zeilen, wie sie die Mittagskarte vom 21.12.2026 ergibt (PDF über Lunchgate)
LINES = """RESTAURANT
MARKTHALLE
MITTAGSKARTE VOM 21. DEZEMBER 2026
VORSPEISEN
Salat oder Suppe kombinierbar mit Hauptgang 4.50
Tagessuppe gross 19.50
Marktsalat gross 19.50
PLATS DU JOUR
Rigatoni von Pasta Mercato 21.00
mit sautierten Shiitake, Schwarzwurzeln, Frühlingszwiebeln,
Chili und Bio Onsen Ei
In Panko panierter Lionsmane Pilz 24.00
auf lauwarmem Kartoffelsalat mit Stangensellerie und Radiesli
Gebratene Schweizer Felchenfilets mit Zitrone 28.50
auf sautiertem Spinat mit Rahm und Pommes Macaire
PLATS DE LA SEMAINE
Vegi-Omelette 20.50
mit Gemüse, Pilzen und Bergkäse
Rindstatar mit getoastetem Baguette 100g / 200g 24.00 / 39.50
Kapern, Zwiebeln und Butter / Schweiz
mit Pommes frites + 9.50
Über Zutaten die Allergien oder Intoleranzen auslösen können, informieren Sie unsere Mitarbei-""".split("\n")


def test_parse_day():
    ds = markthalle.parse_lines(LINES, date(2026, 12, 21))
    assert [d.name for d in ds] == ["Rigatoni von Pasta Mercato", "In Panko panierter Lionsmane Pilz",
                                    "Gebratene Schweizer Felchenfilets mit Zitrone", "Vegi-Omelette",
                                    "Rindstatar mit getoastetem Baguette 100g / 200g"]
    assert ds[0].line == "Tagesgericht" and ds[3].line == "Wochengericht"
    assert ds[0].price_chf == 21.0 and ds[0].description.endswith("Chili und Bio Onsen Ei")
    assert ds[3].vegetarian is True
    assert ds[4].price_chf == 24.0 and ds[4].price_note == "klein; gross 39.50"
    assert ds[4].description.endswith("mit Pommes frites + 9.50")


def test_other_day_is_empty():
    assert markthalle.parse_lines(LINES, date(2026, 12, 22)) == []


def test_from_pdf():
    from conftest import make_markthalle_pdf
    ds = markthalle.fetch(date(2026, 12, 17), lambda url: make_markthalle_pdf())
    assert [(d.name, d.price_chf) for d in ds] == [("Rigatoni von Pasta Mercato", 21.0), ("Vegi-Omelette", 20.5),
                                                   ("Rindstatar mit getoastetem Baguette 100g / 200g", 24.0)]
    assert ds[0].description == "mit sautierten Shiitake, Schwarzwurzeln, Chili und Bio Onsen Ei"
