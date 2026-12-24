# Teststücke City Frame Hamburg

Zwei Stücke à **100 × 100 mm**, gleicher Ort (rund um den Michel, Mitte 53,5478° N / 9,9808° O),
damit man die beiden Maßstäbe direkt nebeneinander vergleichen kann.

| Datei | Maßstab | Zeigt | Höhe | Druckbare Gebäude |
|---|---|---|---|---|
| `teststueck_1-4000_michel.stl` | 1:4.000, Höhen echt | 400 × 400 m | 35,4 mm (Michel) | 170 von 173 (3 zu schmal) |
| `teststueck_1-12500_michel.stl` | 1:12.500, Höhen 2-fach, Michel 1,5× | 1,25 × 1,25 km | 34,1 mm (Michel) | 774 von 1.012 (242 zu schmal) |

Beide sind geschlossene Körper (wasserdicht geprüft), Sockel 2 mm, Wasser 0,8 mm vertieft.
Nichts ist schmaler als 0,8 mm.

![1:4.000](teststueck_1-4000_michel.png)
![1:12.500](teststueck_1-12500_michel.png)

## Druckeinstellungen (Bambu Lab X1 Carbon)

- Filament: PLA matt weiß (wirkt wie das Beispielfoto)
- Düse 0,4 mm, Schichthöhe **0,12 mm** (feine Dächer und Turmspitze)
- 2 Wandlinien, 15 % Füllung, **keine Stützen** nötig
- Flach aufs Druckbett legen, so wie die Datei geladen wird
- Bambu Studio zeigt nach dem Slicen Zeit und Filament

Worauf achten:
- Ist die Michel-Spitze sauber? (bei 1:4.000 ca. 5,5 mm hoch, 0,8 mm dünn)
- Sind die schmalen Gassen zwischen den Häusern noch zu erkennen?
- Ist der Fleet (Ecke hinten rechts) als Vertiefung sichtbar?
- Wie wirkt die Größe der Häuser auf Abstand – reicht 1:12.500 noch, oder lieber 1:4.000?

## Neu erzeugen

```bash
python3 tools/build_map.py <osm-ordner> t4000.json --center 53.5478 9.9808 --scale 4000 --exag 1.0 --plate 100
```

```bash
python3 tools/build_stl.py t4000.json druck/teststueck_1-4000_michel.stl --michel 1.0
```

Für 1:12.500 dasselbe mit `--scale 12500 --exag 2.0` und `--michel 1.5`.
Benötigt `pip install shapely manifold3d trimesh`.
