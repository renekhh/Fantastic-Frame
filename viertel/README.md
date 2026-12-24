# Dein Viertel im Rahmen

Prototyp: Adresse eingeben, echte Karte im Comic-Stil des Miami-Beach-Motivs sehen, Schriftzug, Motiv und Rahmen wählen. Bestellt wird noch nichts.

- `index.html` Seite und Adresssuche, `karte.js` Vektorkacheln lesen und Karte zeichnen, `motive.js` frei gezeichnete Silhouetten.
- `karte/` Kacheln und Straßenverzeichnis für das innere Hamburg, damit die Seite auch ohne Netzzugriff läuft (Claude-Artifact). Erneuern: `python3 tools/karte_packen.py karte`.
- Andere Orte lädt die Seite live: Adresse über Nominatim, Karte über OpenFreeMap. Das geht nur auf einer normalen Webseite, nicht im Artifact.
- Lokal starten: `python3 -m http.server 8770` in diesem Ordner.

Vor einem echten Verkauf nötig: eigener oder bezahlter Adressdienst (der öffentliche Nominatim-Server ist nicht für Shops gedacht), Datenschutzhinweis (die Adresse geht an diesen Dienst), Warenkorb, und die Umwandlung der Vorschau in Druckdaten.

Daten: © OpenStreetMap-Mitwirkende (ODbL), Kacheln OpenFreeMap / OpenMapTiles. Schriften: Squada One, Montserrat (beide OFL).
