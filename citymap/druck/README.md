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

## Hafen & City in Weiß

`hafen_city_weiss.3mf`: Detail 1:4.000, Karte Papier, Wahrzeichen weiß, Wasser und Grün offen, Gitter mit Raster 3,4 mm,
Steg 2,4 mm (Löcher 1,0 mm), Höhe 0,6 mm, Netz Fein. Eine Rolle Jade White (Werkzeug 3), 226,0 × 226,0 × 43,4 mm, ohne Stützen.
Blau und Grün kommen vom bedruckten Stoff dahinter. Die Straßen sind 0,6 mm vertieft, weil sie sonst einfarbig nicht zu sehen wären.
Erzeugt aus dem STL-Export: `python3 druck/druck3mf.py hamburg_detail.json modell.stl druck/hafen_city_weiss.3mf "Hafen City weiß" --kuehl -121 70`.
Im ersten Druck kringelte sich die 0,8 mm dünne Antenne des Fernsehturms. Sie ist jetzt unten 2,0 und oben 1,2 mm dick. Links neben dem Relief steht ein Kühlblock (8 × 20 mm),
damit die Spitze zwischen den Schichten fest wird; er hängt nicht am Relief und wird weggeworfen.

## Miami Beach in sieben Farben

`miami/miami_beach_7_farben.3mf`: „Echte Karte nah“ (1:20.700) mit echten Gebäudehöhen, für den P3C mit 7 Werkzeugen, ohne Pause zum Spulenwechsel.
226,0 × 226,0 × 22,4 mm, 0,2-mm-Schichten, ohne Stützen. Die Grundplatte ist geschlossen (keine Öffnung vor dem Lautsprecher).

| Werkzeug | Filament | Wofür |
|---|---|---|
| 1 | PLA Basic Black | Konturen, Palmen, Grund unter der Stadt |
| 2 | PLA Matte Latte Brown | Häuser |
| 3 | PLA Matte Desert Tan | Straßen, Schrift, Boot, Pier, Wellenlinien |
| 4 | PLA Basic Bambu Green | Parks |
| 5 | PLA Basic Turquoise | Wasser und Grundplatte |
| 6 | PLA Basic Hot Pink | Sonne, Art-déco-Häuser |
| 7 | PLA Matte Lemon Yellow | Strand, Lichtstreifen in der Sonne |

Neu erzeugen (in `druck/miami`):

```bash
python3 osm_laden.py 25.7545 -80.1735 25.8185 -80.1035 osm
python3 hoehen.py osm karte_flach.json karte.json
python3 druck_3mf.py karte.json miami_beach_7_farben.3mf
```

`karte.json` ist zugleich `miami_ausschnitt.json` in der Ansicht. Höhen: OpenStreetMap, 0,15 mm je Meter (3,1-fach überhöht); fehlt der Wert, zählt das Mittel der Nachbarn.
Häuser schmaler als die Düse gehen in der mittleren Höhe ihres Blocks auf. Kartendaten © OpenStreetMap-Mitwirkende (ODbL).

### Variante mit drei Wassertönen

`miami/miami_beach_3_wassertoene.3mf`: gleiche Karte, Platz 2 ist PLA Matte Ice Blue statt Latte Brown. Häuser und Straßen sind beide Desert Tan,
getrennt durch eine 0,7 mm breite schwarze Kontur. Wasser: tief = 0,4 mm Turquoise über Schwarz, mittel = Turquoise deckend, flach = Ice Blue.
Wie dunkel das tiefe Wasser wird, ist geschätzt. `miami/probe_wasser.3mf` (100 × 20 × 1,6 mm) zeigt von links nach rechts 1, 2, 3, 4 und 6 Schichten Turquoise über Schwarz;
die passende Dicke kommt in `druck_3mf.py` nach `TIEF` (Schichten × 0,2 mm).

```bash
WASSER=3 python3 druck_3mf.py karte.json miami_beach_3_wassertoene.3mf
PROBE=1 python3 druck_3mf.py karte.json probe_wasser.3mf
```
