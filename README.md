# Zmittag – Mittagsübersicht für Nose AG im Teams-Kanal

Jeden Werktag um 11:15 Uhr erscheint **ein** Beitrag im Teams-Kanal *Zmittag*. Er zeigt die Tagesmenüs der Mensa Molki (ZHdK), des Bistro Tonino, der Migros Topolino und des Restaurant Viadukt, mit Fotos, Preisen und Vegi-Hinweis. Dazu kommen die Foodtrucks vor dem Toni-Areal und unter „Immer da“ 23 Lokale mit fester Karte (Bill's Burger, Burgermeister, Wurst & Moritz, Banh Mi, anne., Spoon, naanu, die Stände der Markthalle im Viadukt usw.), nur wenn sie heute offen sind. Jeder Lokalname ist ein Link mit der Fussroute ab Hardturmstrasse 171. Es gibt keine Mail und keinen Newsletter. Wer will, schaut in den Kanal. Wer nicht will, bekommt nichts mit, denn Teams meldet neue Beiträge in einem Kanal nur, wenn man die Benachrichtigungen dafür selbst einschaltet.

## Die Karte (interaktive Seite)

Zusätzlich zum Post entsteht jeden Morgen eine Seite im Nose-Look (`public/index.html`):
- **Karte:** auf Nose zentriert, verschieben und zoomen mit Maus oder Fingern. Rote Pins sind Lokale mit Tagesmenü, weisse Pins Lokale mit fester Karte. Ein Klick öffnet ein Fenster mit den Speisen (Foto, Preis, vegi/vegan, Klima), dem Fussweg ab Nose und 👍.
- **Liste darunter:** sortierbar nach Entfernung, Preis (günstigstes Hauptgericht), Beliebtheit (👍) und A–Z, filterbar nach „Jetzt offen“, „Mit Tagesmenü“, „Vegi“ und „Alle“.
- **Wetter oben rechts:** Symbol und Temperatur für 11–14 Uhr (Open-Meteo). Bei Regen oder Schnee erscheint ein roter Hinweis, im Teams-Post ebenfalls.
- **Strassenkarte:** aus OpenStreetMap-Daten selbst gezeichnet (`zmittag/data/map_zurich_west.txt`). Es gibt keine Kartenkacheln, keinen API-Schlüssel und keine Cookies.

**Als Reiter im Teams-Kanal:** Der Workflow veröffentlicht die Seite auf GitHub Pages (*Settings → Pages → Source: GitHub Actions*). Danach im Kanal **+ → Website** die Pages-Adresse eintragen. Dieselbe Adresse als Variable `ZMITTAG_SITE_URL` hinterlegen, dann bekommt der Post einen Knopf „🗺️ Karte“.
*Hinweis:* GitHub Pages ist öffentlich, bei privaten Repos nur mit einem bezahlten Plan. Die Seite enthält nur öffentliche Menüdaten. Wer sie intern halten will, legt `public/index.html` auf SharePoint oder ins Intranet. Die Seite ist eine einzige Datei ohne Abhängigkeiten.
*Beliebtheit:* Auf GitHub Pages zählt 👍 nur im eigenen Browser, weil es dort keinen gemeinsamen Speicher gibt. In der claude.ai-Version zählen die 👍 aller, die die Seite öffnen. Für gemeinsame Zahlen auf Pages bräuchte es einen kleinen Speicher, zum Beispiel eine SharePoint-Liste per Power Automate.

## So funktioniert es

| Schritt | Was passiert |
|---|---|
| Daten holen | **Molki & Tonino:** food2050 (ZFV) liefert Tageskarte (Name, Beschreibung, Preise, Foto, Klimawert) und Wochenplan (vegan/vegetarisch, Allergene). **Topolino:** Die Migros-Seite verlinkt jede Woche neue PDFs. Das Skript liest die Links von der Seite und nimmt das PDF, das den heutigen Tag enthält. **Viadukt:** liest `restaurant-viadukt.ch/mittag` (Menü I–III und Special pro Wochentag). Die Seite nennt kein Datum. Darum wird nur gepostet, wenn auch eine Quelle mit Datum (food2050 oder Topolino) heute ein Menü hat. So erscheint in den Ferien kein veraltetes Menü. **Foodtrucks & „Immer da“:** feste Listen mit Öffnungszeiten in `zmittag/config.py` |
| Prüfen | Stimmt das Datum? Gibt es Gerichte? Fällt eine Quelle aus, zeigt der Post für dieses Lokal einen Hinweis mit Link aufs Original. Die anderen Lokale erscheinen normal |
| Posten | Eine Adaptive Card per Teams-Workflow-Webhook. Sind alle Lokale zu (Ferien, Feiertag), wird nichts gepostet |
| Fehler | Nur an den Betreuer (optionaler zweiter Webhook `ALERT_WEBHOOK_URL`), nie in den Kanal |

Preise: Angezeigt wird die Kategorie **Externe** (dritte food2050-Preisstufe). Preise unter CHF 4.50 bei Molki gelten als Gewichtspreis („pro 100 g“, z. B. *Your Choice*). Diese Regel bitte vor Ort einmal überprüfen.

## Einrichtung (ca. 20 Minuten)

1. **Teams-Kanal:** Kanal *Zmittag* anlegen (Standardkanal-Einstellungen, niemand wird automatisch benachrichtigt).
2. **Workflow-Webhook:** Im Kanal **⋯ → Workflows** öffnen und die Vorlage **„Bei Eingang einer Webhookanforderung im Kanal posten“** wählen. Team und Kanal auswählen, dann die erzeugte URL kopieren.
   *Hinweis:* Die alten „Eingehenden Webhooks“ (Office-365-Connectors) hat Microsoft im Mai 2026 abgeschaltet. Darum braucht es einen Workflow. Er gehört der Person, die ihn anlegt. Tragt am besten eine zweite Person als Mitbesitzer ein, sonst steht der Post still, wenn diese Person das Unternehmen verlässt.
3. **GitHub:** Diesen Ordner als **privates** Repository hochladen. Dann unter *Settings → Secrets and variables → Actions*:
   - Secret `TEAMS_WEBHOOK_URL` = URL aus Schritt 2
   - optional Secret `ALERT_WEBHOOK_URL` = Webhook in einen Chat mit dem Betreuer (für Fehlermeldungen)
   - optional Variable `ZMITTAG_DESIGN` = `kompakt` (Standard), `schaufenster` oder `lust`
4. **Testen:** *Actions → Zmittag → Run workflow* mit „Nur anzeigen“ = an. Die Karte liegt danach als Datei `karte` beim Lauf. Dann einmal mit „Nur anzeigen“ = aus. So landet ein echter Post im Kanal.
5. **Fertig:** Ab dann läuft es werktags automatisch.

Statt GitHub geht jeder Server mit Python 3.11+ und einem Cron-Job:
`15 11 * * 1-5  cd /pfad/zmittag && TEAMS_WEBHOOK_URL=… python -m zmittag`

## Pflege

- **Öffnungszeiten, Ferien, Foodtrucks:** `zmittag/config.py`. Bereits eingetragen: Tonino Betriebsferien 19.12.2026–3.1.2027, Topolino Sonderzeiten 21.–31.12.2026, Foodtruck-Pause über Weihnachten. ZHdK-Semesterferien für die Foodtrucks bitte ergänzen.
- **„Immer da“-Lokale:** Liste `FIXED` in `zmittag/config.py` (Name, Küche, Google-Place-ID für den Route-Link, Öffnungszeiten, Ferien). Lokal hinzufügen = eine Zeile.
- **Gehzeit:** `walk_min` je Lokal in `config.py` eintragen, dann erscheint „🚶 5 Min.“ im Post (bewusst leer, bitte selbst messen).
- **Wenn eine Quelle umgebaut wird:** Der Post zeigt dann „Menü konnte nicht gelesen werden“, und der Betreuer bekommt eine Meldung. Die Adapter liegen in `zmittag/sources/`, die Tests in `tests/` (mit echten Daten vom 17.12.2026).

## Lokal ausprobieren

```bash
pip install -r requirements.txt
python -m pytest -q                       # 40 Tests
python -m zmittag --dry-run --design lust # Karte als JSON ausgeben, nichts senden
python -m zmittag --site public --no-post   # nur die Karten-Seite bauen
```

Die fertige Karte lässt sich im [Adaptive Cards Designer](https://adaptivecards.microsoft.com/designer) ansehen (JSON unter `content` einfügen).

## Rechtliches & Fairness

Die Menüdaten sind öffentlich. Das Skript fragt jede Quelle nur einmal pro Tag ab (wenige Anfragen) und verlinkt immer das Original. Die Fotos werden von food2050 direkt in Teams geladen, nicht kopiert. Falls ihr die Bilder intern prominent nutzt, lohnt sich eine kurze Info an ZFV.
