# Dein Viertel im Rahmen

Prototyp: Adresse eingeben, echte Karte im Comic-Stil des Miami-Beach-Motivs sehen, Schriftzug, Motiv und Rahmen wählen. Bestellt wird noch nichts.

- `index.html` Demoseite; der Teil zwischen „Baustein Anfang“ und „Baustein Ende“ kommt später ins Shopify-Theme. `viertel.css` Aussehen im Stil von fantasticframes.com, alles unter `.ffv`. `viertel.js` Adresssuche und Bedienung, `karte.js` Vektorkacheln lesen und Karte zeichnen, `motive.js` frei gezeichnete Silhouetten.
- `abenteuer.js` zweiter Kartenstil „Retro-Adventure“: 16-Bit-Kachelkarte aus denselben Daten (96 × 96 Kacheln, ein Punkt 0,39 mm, sieben Farben, 0,4-mm-Stufen, Ausschnitt 1,7 km), eigene Figuren, gleiche Schnittstelle wie `karte.js`. Liegt Wasser bis gut 300 m neben dem Ausschnitt, rückt die Karte dorthin; die Herz-Fahne bleibt auf der Adresse, die eigene Straße ist hell gepflastert. Die Burg steht dort, wo am dichtesten gebaut ist, nicht auf einem echten Wahrzeichen. Stile stehen in `viertel.js` unter `STIL`. Keine fremden Spielenamen, Figuren oder Zeichen verwenden. Eine Druckdatei gibt es für diesen Stil noch nicht (einzelne Punkte sind nur eine Düsenbreite breit).
- `sound.js` sechs selbst erzeugte Platzhalter-Klänge, Probehören und Vorschau einer eigenen Audiodatei (bleibt im Browser, wird nirgends hochgeladen).
- `orte.json` weltweite Ortsliste für die Städtevorschläge (DE/AT/CH ab 500, sonst ab 15.000 Einwohnern), erneuern mit `tools/orte_packen.py`. Straßenvorschläge kommen beim Tippen von openplzapi.org, die genaue Lage nach der Auswahl von Nominatim.
- `raum.js` 3D-Ansicht: Karte als Höhenrelief im Rahmen, ein WebGL-2-Shader ohne Bibliothek. Die Höhen kommen aus `karte.js` (`relief:true`).
- Farbwelten „Neon“ (Grundeinstellung, Bambu-Filamente der Miami-Karte), „Klassik“ (hell), „Nacht“ (nur Schwarz und Grau, für alle Motive) und „Sand“ stehen in `karte.js` unter `PALETTEN`.
- Rendering per Mail: Das Formular löst das Ereignis `ffv:rendering` aus (Mail, Werbe-Einwilligung, Angaben). Die Demo speichert und sendet nichts.
- `beispiele.js` die Städte der Galerie, `bsp/` ihre vorab gezeichneten Bilder in beiden Stilen (`id.webp`, `id-abenteuer.webp`; `tools/beispiele_zeichnen.js`).
- `druck/teststueck.py` macht aus einem Kartenausschnitt eine 3MF für Bambu Studio (P3C, fünf Rollen PLA Basic: Black, Gray, Jade White, Bambu Green, Cyan). `druck/teststueck_ottensen.3mf` ist das erste Teststück, 80 × 80 mm. Für den Ausschnitt ohne Emblem `"nackt":true` im Entwurf setzen; die Farben im Bild müssen den Rollen entsprechen. `druck/teststueck_ottensen_gross.3mf` zeigt denselben Stadtteil zum Vergleich in 1:6.200 statt 1:13.000 (`"meter":1400` im Entwurf, Mitte 53.5472/9.9283) mit 0,1-mm-Schichten: `--schicht 0.1 --glatt 0.1`.
- `render/` fotorealistisches Bild aus einem Entwurf (`detail.entwurf` des Ereignisses `ffv:rendering`): `render/auftrag.sh entwurf.json bild.jpg`. Rechnet mit Blender (`pip install bpy opencv-python-headless shapely`, Python 3.13) und Playwright, 1200 px in knapp einer Minute auf vier Kernen.
- `karte/` (auch die Beispielstädte, `tools/karte_packen.py ../karte --beispiele`) Kacheln und Straßenverzeichnis für das innere Hamburg, damit die Seite auch ohne Netzzugriff läuft (Claude-Artifact). Erneuern: `python3 tools/karte_packen.py karte`.
- Andere Orte lädt die Seite live: Adresse über Nominatim, Karte über OpenFreeMap. Das geht nur auf einer normalen Webseite, nicht im Artifact.
- Lokal starten: `python3 -m http.server 8770` in diesem Ordner.

## Einbau in Shopify (noch nicht gemacht)

- Dateien in die Theme-Assets, Pfade in `viertel.css` anpassen (dort gibt es keine Unterordner). Der Ordner `karte/` ist nicht nötig, die Karte kommt live. `window.FFV_KARTE` ändert seinen Ort.
- Der Bestellknopf löst das Ereignis `ffv:bestellen` aus, `event.detail` enthält alle Angaben. Ein Theme-Skript ruft `preventDefault()` auf und legt den Artikel mit diesen Angaben als `properties` in den Warenkorb.

Vor einem echten Verkauf nötig: eigener oder bezahlter Adressdienst (der öffentliche Nominatim-Server ist nicht für Shops gedacht), Datenschutzhinweis (die Adresse geht an diesen Dienst), Warenkorb, Speicherort und Rechtefrage für hochgeladene Sounds, endgültige Soundpacks (GEMA), Preis für Rahmen in Wunschfarbe, Render-Server und Mail-System mit Double-Opt-in, und die Umwandlung der Vorschau in Druckdaten.

Daten: © OpenStreetMap-Mitwirkende (ODbL), Kacheln OpenFreeMap / OpenMapTiles. Orte: GeoNames (CC BY 4.0), Straßen: OpenPLZ API (ODbL). Schriften: Squada One, Inter Tight (beide OFL).
