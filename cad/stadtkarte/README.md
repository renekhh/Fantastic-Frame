# Stadtkarte Miami Beach (Motiv „Miami Beach“ im City-Frame-Konfigurator)

- `osm_laden.py` lädt die OSM-Daten: `python3 osm_laden.py 25.7545 -80.1735 25.8185 -80.1035 osm/`
- `miami.py` macht daraus die Schichtenkarte: `python3 miami.py osm/ squada-one-latin-400-normal.woff2 miami_beach.json vorschau.png`
- `vorlage.py` zeichnet das Vorlagenbild als zweiten Ausschnitt nach: `python3 vorlage.py vorlage.png miami_vorlage.json vorschau.png`. Als letztes Argument an `miami.py` übergeben, kommen Schriftzug, Palmenecke und Boot daraus.
- Echte Karte im Ausschnitt des Vorbilds (gedreht, 1:20.700): `AUSSCHNITT=vorbild python3 miami.py osm/ squada-one-latin-400-normal.woff2 miami_ausschnitt.json vorschau.png miami_vorlage.json barlow-semi-condensed-latin-600-normal.woff2`
- `render_filament.py` rendert eine Karte im Rahmen mit Bambu-Lab-Filamentfarben in Blender (`pip install bpy`): `python3 render_filament.py miami_ausschnitt.json rahmen.json bild.png 2000 48`. `rahmen.json` liegt beim Konfigurator.
- `druck_3mf.py` baut die Druckdateien für den Bambu Lab P3C mit 7 PrintTools ohne Spulenwechsel (Einstellungen aus `p3c_profil.json`): `TEIL=alles python3 druck_3mf.py miami_ausschnitt.json ziel.3mf farben.json`. `TEIL=ohne_logo` und `TEIL=logo` trennen Karte und Logo zum Einkleben, `WERKZEUGE=5` baut die Fassung für 5 PrintTools mit zwei Pausen. `farben.json` lässt sich mit `render_filament.py` rendern.
- Braucht `manifold3d opencv-python-headless shapely numpy fonttools brotli matplotlib` und die freie Schrift Squada One (npm `@fontsource/squada-one`, OFL).
- `miami_beach.json` liegt im Konfigurator neben der `index.html`.

Kartendaten © OpenStreetMap-Mitwirkende (ODbL). Pier, Boot und Palmen sind frei gestaltet.
