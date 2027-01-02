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

## Variante mit Signatur „RK“ (AMS, 2 Farben)
`fanbox_front_wellen_rk.3mf` ist eine Bambu-Studio-Projektdatei: ein Objekt aus zwei Teilen,
die Farben sind schon zugewiesen (Filament 1 Schwarz, Filament 2 Weiß, wie im Fuji-Original).
Einfach öffnen; falls Bambu Studio nach dem Drucker fragt, deinen eigenen Drucker wählen –
die Farbzuordnung bleibt. Der Reinigungsturm ist ausgeschaltet (die Platte füllt fast das ganze Druckbett); das AMS spült beim Farbwechsel über den Abfallschacht.

| Teil | Farbe |
|---|---|
| Wellen (schwarz) | Schwarz – wie das Original: Bambu PLA Basic Black |
| Signatur RK (weiss) | Weiß – wie der Schnee im Original: Bambu PLA Matte White; liegt wie Schnee auf der untersten linken Welle, ca. 15 × 12 mm, 0,6 mm erhaben, folgt der Schräge der Welle |

Vorschau: `vorschau_3d.png`, `vorschau_signatur.png`.

## Drucken
- **Flach liegend**, Wellen nach oben, keine Stützen nötig.
- Schichthöhe 0,12–0,16 mm, damit die Wellen weich aussehen.
- PLA/PETG ist ok. **Kein Metall- oder Carbon-Filament** – das Radar schaut durch die Platte.
- Mit dem AMS: in Bambu Studio „Farbe nach Höhe“ (Höhenbereiche) – z. B. unten dunkelblau, oben hellblau/weiß für Schaumkronen.
- Hinten mit Klebepunkten/doppelseitigem Klebeband am Rand befestigen.

`werkzeug/` enthält die Skripte, mit denen die Platte aus dem Original-3MF erzeugt wurde
(`load.py` → `hm.py` → `patch.py` → `build.py`).

### Ohne Druckerprofil
`fanbox_front_wellen_rk_p3c.3mf` enthält keine Druckereinstellungen: Bambu Studio nimmt beim Öffnen
den gerade eingestellten Drucker (z. B. P3C). Die Teile sind trotzdem Filament 1 (Wellen) und 2 (RK) zugeordnet.

## Einfachste Variante: ohne Farbwechsel (zwei Drucke)
- `frontplatte_schwarz_mit_RK_vertiefung.3mf` – komplett in **Schwarz** drucken. Das „RK“ ist eine Vertiefung (Boden 1,2 mm über der Rückseite).
- `RK_einlage_weiss.3mf` – zwei kleine Teile (R und K, zusammen ca. 15 × 12 mm) in **Weiß** drucken,
  in die Vertiefung drücken, mit einem Tropfen Sekundenkleber fixieren. Sie stehen 0,4 mm über die Welle.
- Spiel 0,12 mm pro Seite. Klemmt es, die Einlage leicht anschleifen; ist sie zu locker, hält der Kleber.

## Kamera-Kappe (macht die Kamera unauffälliger)
`kamera_kappe_schwarz.3mf` – in **Schwarz** drucken. Wird über die Linse des Camera Module 3 Wide
geschoben und liegt auf dem viereckigen Linsenhalter auf (10,8 × 10,8 mm, Linse Ø 6,95 mm laut Datenblatt).
Verdeckt den goldenen Halter und die Platine; nur die Linse bleibt sichtbar. 12,7 × 12,7 × 2,4 mm.
Liegt flach mit der glatten Seite auf dem Druckbett. Die Kamera bleibt als Kamera erkennbar (gewollt, § 8 TDDDG).

## Kamera-Blende (große Scheibe auf der LED-Auflage)
`kamera_blende_schwarz.3mf` – in **Schwarz** drucken, liegt schon richtig herum (sichtbare Seite oben,
damit sie glatt wird und nicht die Struktur des Druckbetts bekommt). Optional: „Glätten/Ironing – nur oberste Fläche“.
- Ø 48 mm unten (passt zwischen die Zentrierkanten der 4 LED-Ring-Polster), Ø 44 mm oben, 3,5 mm dick.
- Unten eine Tasche 13,4 × 13,4 mm für Linsenhalter + Kamera-Kappe, Loch Ø 7,6 mm für die Linse.
- Oberseite bei Z +1,0 (Linse vorne bei +0,74) – deckt das ganze Loch der Frontplatte ab, seitlich sieht man keine Platine mehr.
Maße aus `cad/halterungen/src/fanbox_teile.py` (Kamerakopf) und dem Datenblatt Camera Module 3 Wide. Schnitt: `blende_schnitt.png`.
