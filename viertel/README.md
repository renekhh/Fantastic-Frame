# Dein Viertel im Rahmen

Prototyp: Adresse eingeben, echte Karte im Comic-Stil des Miami-Beach-Motivs sehen, Schriftzug, Motiv und Rahmen wählen. Bestellt wird noch nichts.

- `index.html` Demoseite; der Teil zwischen „Baustein Anfang“ und „Baustein Ende“ kommt später ins Shopify-Theme. `viertel.css` Aussehen im Stil von fantasticframes.com, alles unter `.ffv`. `viertel.js` Adresssuche und Bedienung, `karte.js` Vektorkacheln lesen und Karte zeichnen, `motive.js` frei gezeichnete Silhouetten.
- `karte/` Kacheln und Straßenverzeichnis für das innere Hamburg, damit die Seite auch ohne Netzzugriff läuft (Claude-Artifact). Erneuern: `python3 tools/karte_packen.py karte`.
- Andere Orte lädt die Seite live: Adresse über Nominatim, Karte über OpenFreeMap. Das geht nur auf einer normalen Webseite, nicht im Artifact.
- Lokal starten: `python3 -m http.server 8770` in diesem Ordner.

## Einbau in Shopify (noch nicht gemacht)

- Dateien in die Theme-Assets, Pfade in `viertel.css` anpassen (dort gibt es keine Unterordner). Der Ordner `karte/` ist nicht nötig, die Karte kommt live. `window.FFV_KARTE` ändert seinen Ort.
- Der Bestellknopf löst das Ereignis `ffv:bestellen` aus, `event.detail` enthält alle Angaben. Ein Theme-Skript ruft `preventDefault()` auf und legt den Artikel mit diesen Angaben als `properties` in den Warenkorb.

Vor einem echten Verkauf nötig: eigener oder bezahlter Adressdienst (der öffentliche Nominatim-Server ist nicht für Shops gedacht), Datenschutzhinweis (die Adresse geht an diesen Dienst), Warenkorb, und die Umwandlung der Vorschau in Druckdaten.

Daten: © OpenStreetMap-Mitwirkende (ODbL), Kacheln OpenFreeMap / OpenMapTiles. Schriften: Squada One, Inter Tight (beide OFL).
