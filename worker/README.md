# Bewertungs-Server für Zmittag

Ein kleiner Cloudflare Worker mit einer D1-Datenbank. Er speichert pro Gerät und Lokal eine Bewertung
von 1 bis 5. Das Gerät schickt dafür eine zufällige Nummer, die nur in seinem Browser liegt. Namen oder
andere Personendaten werden nicht gespeichert.

Kosten: keine. Der Gratisplan von Cloudflare erlaubt 100'000 geschriebene und 5 Millionen gelesene
Zeilen pro Tag. Wird ein Limit erreicht, schlagen die Anfragen bis Mitternacht (UTC) fehl. Es wird
nie etwas verrechnet, solange kein bezahlter Plan gewählt ist.

## Einrichten (einmalig)

1. **Konto:** Auf https://dash.cloudflare.com ein kostenloses Konto anlegen.
2. **workers.dev aktivieren:** Im Dashboard links auf «Workers & Pages» klicken. Beim ersten Besuch
   fragt Cloudflare nach einer Subdomain (z. B. `nose-zmittag`). Diese bestätigen.
3. **Account-ID kopieren:** Steht rechts auf der Seite «Workers & Pages» unter «Account ID».
4. **API-Schlüssel erstellen:** Oben rechts Profil → «My Profile» → «API Tokens» → «Create Token» →
   «Create Custom Token». Berechtigungen:
   - Account → **Workers Scripts** → Edit
   - Account → **D1** → Edit

   Unter «Account Resources» nur dein Konto wählen. Erstellen und den Schlüssel kopieren
   (er wird nur einmal angezeigt).
5. **In GitHub eintragen:** Repository → Settings → Secrets and variables → Actions → «New repository
   secret»:
   - `CLOUDFLARE_API_TOKEN` = der Schlüssel aus Schritt 4
   - `CLOUDFLARE_ACCOUNT_ID` = die ID aus Schritt 3
6. **Hochladen:** Actions → «Zmittag – Bewertungs-Server» → «Run workflow». Am Ende steht die Adresse
   des Servers in der Zusammenfassung, z. B. `https://zmittag-votes.nose-zmittag.workers.dev`.
7. **Adresse eintragen:** Settings → Secrets and variables → Actions → Reiter «Variables» →
   `ZMITTAG_VOTE_API` = diese Adresse. Ab dem nächsten Bau zeigt die Seite die gemeinsamen Bewertungen.

## Schnittstelle

- `GET /scores?device=<id>` → `{ scores: { lokal: { avg, n } }, mine: { lokal: punkte } }`
- `PUT /vote` mit `{ device, place, score }` → Punkte 1–5 setzen oder ändern, `score: 0` nimmt die
  Stimme zurück. Nur von den Seiten in `ALLOWED_ORIGINS` (wrangler.toml) erlaubt.

Tests: `node --test test/worker.test.mjs`
