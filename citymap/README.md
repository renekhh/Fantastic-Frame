# City Frame Hamburg – 3D-Konfigurator (Prototyp)

Idee: Der Fantastic Frame (250,7 × 250,7 mm) bekommt vorn ein **3D-gedrucktes Stadtrelief**.
Kunden wählen online Wahrzeichen aus, setzen sie auf die Karte und hören über den
**Lautsprecher im Rahmen** den passenden Stadtklang („City Sound“).

Dieser Ordner ist ein Browser-Prototyp für Hamburg mit vier Wahrzeichen:
Elbphilharmonie, Michel, Fernsehturm (Heinrich-Hertz-Turm) und Millerntor-Stadion.

## Was der Prototyp kann

- Gerechnet auf die echte **Bildfläche des Fantastic Frame: 226,4 × 226,4 mm** (aus der STEP-Analyse,
  `cad/analyse/ANALYSE.md`). Der Rahmen in der Vorschau ist das echte CAD-Netz (`rahmen.json`,
  aus `cad/animation/teile.json`). Das Relief liegt mit 1,6 mm Sockel in der Tasche auf der Trägerplatte.
- Zwei Maßstäbe aus OpenStreetMap:
  - **Detail 1:4.000** – 0,9 × 0,9 km, Hafen bis Michel, Höhen echt (ähnlich wie gängige 3D-City-Prints).
    Elphi und Michel am echten Ort; Fernsehturm und Millerntor liegen außerhalb und stehen an einem festen Platz.
  - **Alle vier 1:11.500** – 2,6 × 2,6 km, der engste Ausschnitt, in dem Elphi, Michel, Millerntor und
    Fernsehturm alle am echten Ort stehen; Höhen 1,5-fach.
  - **Volkspark (HSV)** – eigenes Motiv mit drei Zoomstufen, Volksparkstadion jeweils über dem Lautsprecher:
    Nah 1:2.500 (0,57 km, Stadion 95 mm, Barclays Arena am Rand), Mittel 1:4.000 (0,9 km, Stadion 60 mm,
    Trainingsplätze, Arena, Volkspark) und Weit 1:6.000 (1,4 km, Stadion 40 mm, Höhen 1,5-fach).
    Das Spielfeld ist immer offen (dahinter sitzt der Lautsprecher, wie bei der Fanbox); in Mittel und Weit bringt
    „Grün offen“ mehr Klangfläche (12 % bzw. 32 % des Lautsprechers). Das Stadion ist ein geschlossener Ring:
    Fassade 30 m, Dach bis 36 m, Ober- und Unterrang mit Logenband. Gedruckte Details im Stil der HSV-Fanbox:
    Kissendach (44 Felder, 5 Reihen, bis 1,2 mm gewölbt, tiefe Fugen) und Fassadenfalten unter jeder Fuge –
    in Nah und Mittel; in Weit ist das Dach dafür zu schmal. Keine Masten. Klang: Stadion, HSV-Rufe, Stadionhorn.
  - **St. Pauli & DOM** – eigenes Motiv: Hamburger DOM auf dem Heiligengeistfeld über dem Lautsprecher
    (Riesenrad 2,2-fach vergrößert als Blickfang an der Südspitze beim Eingang Millerntorplatz, Richtung Reeperbahn; Buden
    und Karussells unregelmäßig über den ganzen Platz verteilt, mit Hauptgasse, frei von Stadion und Häusern), Millerntor und Tanzende Türme (85 m und 75 m mit
    Knick, auf gemeinsamem Sockel). Nah 1:5.000 (1,1 km) und Weit 1:7.500 (1,7 km, mit Reeperbahn,
    Landungsbrücken und Elbe, Höhen 1,5-fach). Klang: Jahrmarktsorgel, Stadionchor, Clubbass vom Kiez.
  - **Millerntor** (in allen Motiven): vier eigene Tribünen mit Backsteinfassade und offenen Ecken, Gegengerade zum
    DOM mit weißem Dach und Dreiecks-Bindern, Haupttribüne mit Solardach, Nordkurve mit roten Sitzen, Eckgebäude
    an der Südkurve.
  - **Spielfeld immer offen**: Bei Volkspark und Millerntor ist das Spielfeld (105 × 68 m) stets ausgespart,
    auch bei „Geschlossen“, weil dahinter der Lautsprecher sitzt wie bei der HSV-Fanbox. Das Spielfeld
    zählt als Rasen: darunter liegt derselbe Stoff wie unter den Grünflächen (beim bedruckten Stoff grün, sonst die
    gewählte Stofffarbe), und Gitter oder ganz offen gilt genauso wie für Wasser und Grün. Die frühere Option
    „Rasen offen“ entfällt (gespeicherte Einstellungen werden umgestellt).
  - **Übersicht 1:12.500** – 2,8 × 2,8 km, alle vier Wahrzeichen am echten Ort, Höhen 2-fach überhöht.
- **Druckprüfung**: Alles schmaler als 0,8 mm (zwei Bahnen der 0,4-mm-Düse) wird entfernt und in der
  Vorschau rot gezeigt. Detail: 24 von 503 Gebäuden zu schmal, Übersicht: 1.535 von 5.204.
  Wahrzeichen werden nie dünner als 0,8 mm gebaut (z. B. Antenne des Fernsehturms).
- Lautsprecherfeld (98 × 98 mm) einblendbar – dort muss das Relief Schall durchlassen.
- Wahrzeichen stehen **fest an ihrem Platz** (kein Verschieben, keine Drehung). Hinzufügen/entfernen und
  die Größe ändern geht; am echten Standort wird das einfache OSM-Gebäude ausgeblendet. Das Elphi-Dach folgt
  der Welle des Originals (Spitze 110 m im Westen) und ist als geschlossene Fläche gebaut.
- Rahmenfarbe (Schwarz, Weiß, Eiche) und Kartenstil (Papier, Ganz weiß, Hafen, Nacht, Ganz schwarz) – „Ganz schwarz“ ist ein einziger Ton und lässt sich mit einer Rolle drucken, Straßen sind dort 0,8 mm und Wasser 1,0 mm vertieft, in Vorschau und STL; „Nacht“ färbt Häuser und Wahrzeichen schwarz, Straßen, Grund, Wasser, Grün und Stoff grau.
- **Wahrzeichen bunt / weiß (wie gedruckt)**: weiß zeigt nur die Teile, die auch in der STL landen
  (ohne Fensterbänder, Uhren usw.), in der Hausfarbe der Karte.
- City Sound: synthetisch erzeugt (Wellen, Möwen, Schiffshorn, Glocken, Stadionchor, Orgel, Wind).
  Im Produkt kämen echte Aufnahmen auf die SD-Karte.
- „Konfiguration kopieren“ liefert die Positionen in mm als JSON.
- **„Als STL exportieren“** baut die aktuelle Ansicht (Sockel, Wasser vertieft, Gebäude, Wahrzeichen in
  gewählter Position/Größe) direkt im Browser zu einer Druckdatei 226,4 × 226,4 mm zusammen
  (manifold-3d als WebAssembly, `lib/`). Detail-Export ist geschlossen; in der Übersicht kann es
  einzelne berührende Gebäudekanten geben, die der Slicer automatisch repariert.
- **Zurücksetzen** holt alle Wahrzeichen des Ausschnitts zurück auf die Karte, an ihren vorgesehenen Platz, in
  Originalgröße und -drehung (dazu Rahmen, Stil, Klangfläche des aktuellen Motivs auf Standard); „Rückgängig“
  bleibt 8 Sekunden sichtbar.
- **Fugen statt Farben:** Wo in der Farbansicht zwei Farben aneinanderstoßen, hat das gedruckte Modell eine Stufe
  oder Fuge, damit es auch einfarbig Kontur hat: Volksparkstadion (Schattenfuge unter dem Dach außen und innen,
  Umgang mit Logenwand zwischen Ober- und Unterrang), Elphi (Plaza-Fuge zwischen Backstein und Glas, die drei dunklen Geschosslinien als umlaufende Fugen 0,4 mm),
  Fernsehturm (rot-weiße Antenne abwechselnd dicker und dünner).
- **Bedruckter Stoff (Standard):** Unter offenen Flächen liegt ein bedruckter Stoff – blau unter dem Wasser, grün
  unter Grünflächen und Rasen. Einfarbige Stoffe (Blau, Grün, Schwarz, Rot, Sand) bleiben wählbar.
- **Einstellungen je Motiv:** Rahmenfarbe, Kartenstil, Wahrzeichen bunt/weiß, Klangfläche und Stoff werden pro Motiv
  (Hafen, Volkspark, St. Pauli) gespeichert und nicht auf die anderen übertragen. „Originalgröße“ setzt ein einzelnes Wahrzeichen auf seine Größe zurück.
- OSM-Häuser unter einem Wahrzeichen werden automatisch ausgeblendet (Vorschau und STL), z. B. beim frei
  platzierten Millerntor in der Detailkarte.
- **Klangfläche**: Wasser, Grün oder beides offen drucken; darunter liegt farbiger Stoff (Farbe wählbar),
  der Schall geht durch. „Mit Gitter“ legt ein 0,6 mm hohes Gitter (0,8-mm-Stege, 4 mm Raster) in die
  Öffnungen, so bleibt das Relief ein Teil; „Ganz offen“ ergibt Einzelteile zum Aufkleben auf den Stoff.
  3 mm Rand bleiben geschlossen, unter Häusern und Wahrzeichen bleibt immer Boden. Straßen und Bahn über
  offenen Flächen bleiben als Brücken-Stege stehen (mind. 1,2 mm breit). Angezeigt wird, wie viel
  Wasser bzw. Grün über dem Lautsprecherfeld liegt (Detail: Wasser 23 %, Grün 6 %; Übersicht: Wasser 1 %,
  Grün 16 %).

## Gitter einstellbar

Bei „Mit Gitter“ erscheinen drei Regler: **Raster** 2–10 mm, **Steg** 0,8–2,4 mm (ab zwei Düsenbahnen) und
**Höhe** 0,4–1,6 mm (bis zur Sockelstärke). Die 3D-Ansicht, die offene Fläche über dem Lautsprecher und die STL
folgen sofort; darunter steht die Lochgröße und wie viel Prozent das Gitter durchlässt (Standard 4 / 0,8 / 0,6 mm:
Löcher 3,2 mm, 64 %). Jedes Loch bleibt mindestens 1 mm groß. Die Einstellung gilt für alle Motive.

## Überhänge (Druck ohne Stützen)

„Druckprüfung zeigen“ prüft jetzt auch die Wahrzeichen auf Überhänge: Sie werden wie im STL-Export vereinigt und in
0,2-mm-Schichten geschnitten. Was weiter als 45° über die Schicht darunter hinausragt, wird rot markiert und mit
Fläche und Höhe unter „Druckbarkeit“ genannt. Streifen unter 0,2 mm Breite (bis etwa 60° oder Kanten bis 0,4 mm Tiefe)
gelten als druckbar. Die Wahrzeichen sind so gebaut, dass alle Motive ohne Stützen drucken:

- **Fernsehturm**: unter jeder Scheibe ein 45°-Kegel zum Schaft; breite Antennenringe unten schräg.
- **Millerntor**: Tribünendächer als Keil, Unterseite 45° zurück in die Ränge.
- **Michel**: Säulen der Laterne stehen ganz auf dem Steinsockel.
- **Elbphilharmonie**: Plaza-Fuge und Geschossfugen mit 45°-Oberkante.
- **Volksparkstadion**: Schattenfugen unter Dachkante und Dachrand mit 45°-Oberkante.
- **Riesenrad**: offenes Rad mit sechs Speichen (45°, 90°, 135° – keine flacher als 45°). Die beiden oberen
  Fenster laufen spitz zu (45°-Oberkante), damit der Kranz innen nicht frei überhängt; ein Stationshaus unter dem
  Rad trägt den unteren Bogen. Gondeln als auf der Spitze stehende Quadrate, deren unterste Ecke auf dem Kranz liegt. Karussells unten schmaler.

Ergebnis: alle Formate (Hafen, Volkspark, St. Pauli) zeigen „keine – Wahrzeichen drucken ohne Stützen“, auch mit
feinem Netz. Die Prüfung läuft im Browser in etwa einer Sekunde.

## Netzfeinheit

Unter „Für die Fertigung“ lässt sich die Feinheit der Wahrzeichen-Netze wählen: **Grob** (×0,5), **Normal**,
**Fein** (×2) und **Sehr fein** (×3). Sie steuert Rundungen (Zylinder, Kugeln, Riesenrad), das Kissendach und den
Ring des Volksparkstadions sowie die Dachwelle der Elphi. Bewusst kantige Formen (Achteck-Turm, Säulen) bleiben
unverändert; die Gebäude der Karte kommen aus OSM und ändern sich nicht. Beispiel Volkspark Nah 1:2.500:
Grob 26.000 Dreiecke (1,3 MB STL), Sehr fein 560.000 Dreiecke (28 MB STL). Die Einstellung gilt für alle Motive.

## Fotorealistisch rendern (Blender)

„3D-Szene für Blender (GLB)“ speichert die aktuelle Ansicht mit Rahmen, Relief, Wahrzeichen und Stoff
(Materialnamen `cityframe_…`). Im claude.ai-Artifact kommt die Datei als `.zip` (dort sind `.glb`-Downloads nicht
erlaubt); Doppelklick entpackt die `.glb`. `tools/render_blender.py` macht daraus ein Produktfoto mit Cycles: mattes PLA mit
feinen 0,2-mm-Schichtlinien, Stoff mit Webstruktur, Rahmen mit leichtem Glanz, Studiolicht und Hohlkehle.

```bash
blender -b -P tools/render_blender.py -- cityframe-hamburg-detail-bunt.glb bild.png --samples 128 --res 1600 1200
```

Die GLB enthält die Kamera des Konfigurators: Blender rendert standardmäßig genau die Ansicht, die gerade zu sehen
war (`--view aktuell`). Feste Produktansichten: `--view konfig`, `schraeg`, `vorn`, `oben`.
Licht und Tisch: `--licht nacht` (dunkler Raum, warme Tischlampe, kühles Mondlicht) und `--tisch holz` (Rahmen liegt
auf einem Holztisch); Standard ist `--licht studio --tisch hell`. Im Add-on stehen dieselben Optionen im Panel.
Beispiel: `renders/stpauli-nacht.png`. `--gpu` nutzt die
Grafikkarte (auf dem Mac Metal), `--blend szene.blend` speichert die Szene zum Weiterbearbeiten. Ohne Blender-App
geht es auch mit dem Python-Modul `bpy` (`pip install bpy`, dann `python tools/render_blender.py …`).
Auf 4 CPU-Kernen dauert 1600 × 1200 mit 128 Samples gut 3 Minuten. Beispiel: `renders/hafencity-detail.png`.

### Direkt an Blender senden (Add-on)

1. In Blender: Bearbeiten › Einstellungen › Add-ons › (Menü oben rechts) „Von Datenträger installieren…“ →
   `tools/render_blender.py` wählen und das Add-on „City Frame“ aktivieren.
2. Im 3D-Fenster die Seitenleiste öffnen (Taste N) › Reiter „City Frame“ › **Empfang starten**. Dort auch
   Licht (Studio / Nacht) und Tisch (hell / Holz) wählen – gilt für die nächste gesendete Szene.
3. Im Konfigurator **An Blender senden**: Blender baut die Szene mit Materialien, Licht und der aktuellen Kamera auf
   und schaltet die Ansicht auf die Kamera. **Jetzt rendern** im Panel erzeugt das Bild (Cycles, Grafikkarte),
   gespeichert auf dem Schreibtisch als `cityframe-<Format>-<Farben>.png`.

Der Empfänger lauscht nur auf `127.0.0.1:47800` und nimmt nur Szenen von localhost, der Netlify-Seite und claude.ai an.
Safari und manche Browser-Sandboxes (auch das claude.ai-Artifact) können die Verbindung zu localhost blockieren –
dann die GLB/ZIP speichern und in Blender über Datei › Importieren laden, oder per Skript wie oben rendern.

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
`https://api.openstreetmap.org/api/0.6/map?bbox=…`) und schreibt die kompakte Karte.
Wahrzeichen-Koordinaten stehen oben im Skript, `--tiles` muss das von den Kacheln abgedeckte Gebiet nennen.

```bash
pip install shapely
python3 tools/build_map.py <osm-ordner> hamburg_detail.json --center 53.5450 9.9815 --scale 4000 --exag 1.0
```

```bash
python3 tools/build_map.py <osm-ordner> hamburg_uebersicht.json --center 53.55215 9.9760 --scale 12500 --exag 2.0
```

```bash
python3 tools/build_map.py <osm-ordner> hamburg_alle.json --center 53.55215 9.9760 --scale 11500 --exag 1.5
```

```bash
# St. Pauli & DOM (Hafen-Kacheln); ebenso 7500 mit --center 53.5525 9.9690 --exag 1.5
python3 tools/build_map.py <osm-ordner> hamburg_stpauli_5000.json --center 53.5537 9.9700 --scale 5000 --exag 1.0
```

```bash
# Volkspark: Kacheln 53.5790–53.5955 N, 9.8820–9.9150 E; Mitte 10 mm südlich vom Stadion (Lautsprecher)
python3 tools/build_map.py <osm-volkspark> hamburg_volkspark_4000.json --center 53.58687 9.89869 --scale 4000 \
  --exag 1.0 --tiles 53.5790 9.8820 53.5955 9.9150   # ebenso 2500 (53.58697) und 6000 (53.58664, --exag 1.5)
```

## Nächste Schritte (Vorschlag)

1. STL-Export für den ganzen Rahmen (226,4 mm) aus der Konfiguration – Teststücke gibt es schon in `druck/`.
2. Testdruck eines 60 × 60-mm-Stücks in beiden Maßstäben auf dem X1C (0,4- und 0,2-mm-Düse vergleichen).
3. Wahrzeichen als eigene, detailliertere Druckteile (zum Einstecken/Kleben), damit der
   Kunde sie wirklich frei anordnen kann.
4. City Sound: echte Aufnahmen (Lizenz klären), Wiedergabe über den Lautsprecher der Fanbox.

Kartendaten © OpenStreetMap-Mitwirkende, ODbL – die Quellenangabe muss auch auf dem Produkt/der Website stehen.

## Lokal ansehen

`cityframe-hamburg-lokal.html` direkt öffnen: eine Datei, läuft ohne Server und ohne Internet. `index.html` braucht dagegen einen Webserver, weil sie ihre Karten nachlädt. Nach Änderungen an `index.html` oder den Karten neu bauen: `node tools/einzeldatei.js ORDNER` (Pakete stehen im Kopf des Skripts).

## Spielfeld im Millerntor

Im Motiv „Hafen & City“ ist der Rasen geschlossen: eine 0,6 mm hohe Platte, die Linien sind 0,6 mm breite Fugen. In „St. Pauli & DOM“
bleibt das Feld offen, weil dort der Lautsprecher dahinter liegt, ebenso im Volksparkstadion.

## Rand

Kein halbes Haus am Rahmen: Was der Kartenrand anschneidet, fällt beim Laden weg; große, fast vollständige Häuser bleiben und enden 1,2 mm vor
der Kante. Wahrzeichen bleiben ganz auf der Karte. Gilt für alle Motive, in Vorschau und STL. `druck3mf.py` macht die Karte 226,0 mm groß,
weil die Öffnung des Rahmens nur 226,46 mm misst.
