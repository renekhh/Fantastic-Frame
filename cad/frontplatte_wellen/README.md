# Frontplatte „Wellen“ (Abdeckung für die Vorderseite)

Wellen-Relief aus dem Hintergrund des Mount-Fuji-Bilds (ohne Berg, Schnee und Schild),
auf das Fanbox-Fenster angepasst und mit Öffnung für die Kamera.

| | |
|---|---|
| Datei | `fanbox_front_wellen.3mf` (in Bambu Studio öffnen) |
| Größe | 226,4 × 226,4 mm (wie die alte Acrylscheibe) |
| Dicke | 2,0 mm Grundplatte + bis 1,5 mm Wellen = max. 3,5 mm |
| Kamera | genau in der Mitte: hinten Ø 12 mm, nach vorne kegelförmig auf ca. Ø 25 mm (die 120°-Weitwinkel-Linse sieht nicht den Rand) |
| Ring um die Kamera | ruhige, flache Zone Ø 26–40 mm, geht weich in die Wellen über |

## Variante mit Schnee und Signatur (AMS)
`fanbox_front_wellen_schnee.3mf` besteht aus drei Teilen. Beim Öffnen fragt Bambu Studio,
ob es **ein Objekt mit mehreren Teilen** laden soll: **Ja** wählen. Dann jedem Teil eine Farbe geben:

| Teil | Farbe (Vorschlag) |
|---|---|
| Wellen (blau) | Dunkelblau |
| Schnee (weiss) | Weiß, 0,6 mm dicke Schicht auf den Wellenkämmen; die Kämme laufen zur Kamera und zur Signatur hin spitz aus |
| Signatur RK | Weiß (oder eine Akzentfarbe), dezent links unten, ca. 20 × 13 mm, 0,5 mm erhaben |

Höchster Punkt: 3,9 mm (Signatur), passt weiter unter den Rahmenrand.

## Drucken
- **Flach liegend**, Wellen nach oben, keine Stützen nötig.
- Schichthöhe 0,12–0,16 mm, damit die Wellen weich aussehen.
- PLA/PETG ist ok. **Kein Metall- oder Carbon-Filament** – das Radar schaut durch die Platte.
- Mit dem AMS: in Bambu Studio „Farbe nach Höhe“ (Höhenbereiche) – z. B. unten dunkelblau, oben hellblau/weiß für Schaumkronen.
- Hinten mit Klebepunkten/doppelseitigem Klebeband am Rand befestigen.

`werkzeug/` enthält die Skripte, mit denen die Platte aus dem Original-3MF erzeugt wurde
(`load.py` → `hm.py` → `patch.py` → `build.py`).
