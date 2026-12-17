# City Frame Hamburg – 3D-Konfigurator (Prototyp)

Idee: Der Fantastic Frame (250,7 × 250,7 mm) bekommt vorn ein **3D-gedrucktes Stadtrelief**.
Kunden wählen online Wahrzeichen aus, setzen sie auf die Karte und hören über den
**Lautsprecher im Rahmen** den passenden Stadtklang („City Sound“).

Dieser Ordner ist ein Browser-Prototyp für Hamburg mit vier Wahrzeichen:
Elbphilharmonie, Michel, Fernsehturm (Heinrich-Hertz-Turm) und Millerntor-Stadion.

## Was der Prototyp kann

- Echte Karte aus OpenStreetMap: ca. 3,3 × 3,3 km Innenstadt/Hafen, rund 5.600 Gebäude,
  Elbe, Alster, Fleete, Parks, Straßen. Maßstab ca. 1:13.900 auf 240 × 240 mm, Höhen 2,2-fach überhöht.
- Wahrzeichen hinzufügen/entfernen, **mit der Maus oder dem Finger verschieben**, drehen, vergrößern,
  zurück an den echten Standort setzen. Am echten Standort wird das einfache OSM-Gebäude ausgeblendet.
- Rahmenfarbe (Schwarz, Weiß, Eiche) und Kartenstil (Papier, Hafen, Nacht).
- City Sound: synthetisch erzeugt (Wellen, Möwen, Schiffshorn, Glocken, Stadionchor, Orgel, Wind).
  Im Produkt kämen echte Aufnahmen auf die SD-Karte.
- „Konfiguration kopieren“ liefert die Positionen in mm als JSON – die Grundlage für die Druckdatei.

## Lokal starten

Die Seite lädt `hamburg.json` nach, deshalb braucht es einen kleinen Webserver
(Doppelklick auf `index.html` reicht nicht):

```bash
cd citymap
python3 -m http.server 8000
```

Dann im Browser `http://localhost:8000` öffnen.

## Karte neu erzeugen (anderer Ausschnitt / andere Stadt)

`tools/build_map.py` liest OSM-Kacheln (`*.osm`, z. B. von
`https://api.openstreetmap.org/api/0.6/map?bbox=…`) und schreibt die kompakte `hamburg.json`.
Ausschnitt und Wahrzeichen-Koordinaten stehen oben im Skript.

```bash
pip install shapely
python3 tools/build_map.py <ordner-mit-osm-kacheln> hamburg.json
```

## Nächste Schritte (Vorschlag)

1. STL-Export: Relief + Wahrzeichen als Druckdatei (Bambu X1C, Multicolor über AMS).
2. Testdruck 1:1 auf dem Rahmen – Lesbarkeit der Gebäude bei 1:13.900 prüfen, ggf. Ausschnitt verkleinern.
3. Wahrzeichen als eigene, detailliertere Druckteile (zum Einstecken/Kleben), damit der
   Kunde sie wirklich frei anordnen kann.
4. City Sound: echte Aufnahmen (Lizenz klären), Wiedergabe über den Lautsprecher der Fanbox.

Kartendaten © OpenStreetMap-Mitwirkende, ODbL – die Quellenangabe muss auch auf dem Produkt/der Website stehen.
