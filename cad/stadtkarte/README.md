# Stadtkarte Miami Beach (Motiv „GTA 6“ im City-Frame-Konfigurator)

- `osm_laden.py` lädt die OSM-Daten: `python3 osm_laden.py 25.7545 -80.1735 25.8185 -80.1035 osm/`
- `miami.py` macht daraus die Schichtenkarte: `python3 miami.py osm/ squada-one-latin-400-normal.woff2 miami_beach.json vorschau.png`
- Braucht `shapely numpy fonttools brotli matplotlib` und die freie Schrift Squada One (npm `@fontsource/squada-one`, OFL).
- `miami_beach.json` liegt im Konfigurator neben der `index.html`.

Kartendaten © OpenStreetMap-Mitwirkende (ODbL). Pier, Boot und Palmen sind frei gestaltet.
