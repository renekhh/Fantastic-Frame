# Kaminfeuer mit LED-Ring – erster Test mit dem Raspberry Pi

Der **16er-LED-Ring** flackert wie ein **Kaminfeuer**, wie eine **Kerze** oder wie **Glut**. Kamera und Radar braucht es dafür nicht. Nebenbei prüfst du damit den Pi, das Netzteil und die Verkabelung des LED-Rings.

Vorschau, wie es ungefähr aussieht: `vorschau_kamin.gif`, `vorschau_kerze.gif`, `vorschau_glut.gif`

---

## Was du brauchst

- Raspberry Pi Zero 2 WH, Netzteil, microSD-Karte
- LED-Ring, 3 Jumper-Kabel (Buchse–Buchse), 3 WAGO-Klemmen
- einen PC oder Laptop im selben WLAN

## Schritt 1: microSD-Karte vorbereiten (am PC, ca. 15 Minuten)

1. Den **Raspberry Pi Imager** von raspberrypi.com/software installieren und starten.
2. Auswählen:
   - **Gerät:** Raspberry Pi Zero 2 W
   - **Betriebssystem:** *Raspberry Pi OS (other)* → **Raspberry Pi OS Lite (64-bit)**
   - **Speicher:** deine microSD-Karte
3. Bei der Frage nach den Einstellungen **„Bearbeiten“** wählen:
   - **Hostname:** `fanbox`
   - **Benutzername und Passwort:** frei wählen und **merken!**
   - **WLAN:** Name und Passwort deines WLANs, Land **DE**
   - Reiter **Dienste:** **SSH aktivieren** (mit Passwort)
4. Schreiben lassen. ✅ Der Imager meldet „erfolgreich“.

## Schritt 2: LED-Ring anschließen (Strom noch AUS!)

| LED-Ring (Eingang „DI/DIN“) | über WAGO + Jumper-Kabel an | Pi-Pin |
|---|---|---|
| **5V** (meist rot) | → | **Pin 2** |
| **GND** (meist weiß) | → | **Pin 6** |
| **DIN** (meist grün) | → | **Pin 19** |

**So findest du die Pins:** Leg den Pi so hin, dass die Stiftleiste **oben** ist und der SD-Karten-Schlitz **links**.
- Pin 1 ist dann **unten links**.
- Die **untere Reihe** sind die ungeraden Pins (1, 3, 5 …).
- Die **obere Reihe** sind die geraden Pins (2, 4, 6 …).
- Pin 2 ist also **oben ganz links**, Pin 6 ist **oben die dritte von links**, Pin 19 ist **unten die zehnte von links**.

⚠️ **5V nur an Pin 2 (oder Pin 4).** Ein falscher Pin kann den Pi beschädigen. Vor dem Einschalten jede Ader noch einmal prüfen.

## Schritt 3: Einschalten und verbinden

1. Die microSD in den Pi stecken und das Netzteil anschließen. Die grüne LED am Pi blinkt.
2. Etwa **2 Minuten warten**. Beim ersten Start braucht der Pi länger.
3. Am PC ein Terminal öffnen:
   - **Windows:** Starttaste → „PowerShell“
   - **Mac:** „Terminal“
4. Eingeben (`rene` durch deinen Benutzernamen ersetzen):
   ```
   ssh rene@fanbox.local
   ```
   Die Frage „Are you sure…“ mit `yes` beantworten und dann das Passwort eingeben. Beim Tippen siehst du keine Zeichen, das ist normal.
   ✅ Es erscheint eine Zeile wie `rene@fanbox:~ $`.

## Schritt 4: Programm installieren (einmalig, ca. 5 Minuten)

Diese Zeilen **einzeln** kopieren, einfügen und jeweils Enter drücken:
```
sudo apt-get install -y git
git clone https://github.com/renekhh/fantastic-frame.git
bash fantastic-frame/software/kaminfeuer/install.sh
sudo reboot
```
Nach dem Neustart etwa 1 Minute warten und wieder verbinden: `ssh rene@fanbox.local`

## Schritt 5: Testen 🔥

**Zuerst der Farbtest:**
```
python3 fantastic-frame/software/kaminfeuer/kaminfeuer.py --test
```
✅ Der Ring leuchtet nacheinander **rot, grün, blau, weiß**, danach wandert ein Licht im Kreis.

**Dann das Kaminfeuer:**
```
python3 fantastic-frame/software/kaminfeuer/kaminfeuer.py
```
Beenden mit **Strg + C**.

### Weitere Möglichkeiten

| Befehl (anhängen) | Wirkung |
|---|---|
| `--modus kerze` | ruhige Kerze |
| `--modus glut` | glimmende Glut |
| `--tempo 0.3` | langsamer, ruhiger (0.2 = sehr ruhig, 0.5 = Standard, 1.0 = schnell) |
| `--helligkeit 0.3` | dunkler; Werte von 0.05 bis 1.0, Standard ist 0.5 |
| `--unten 4` | LED Nummer 4 sitzt unten, dort brennt das Feuer am stärksten |

Beispiel: `python3 fantastic-frame/software/kaminfeuer/kaminfeuer.py --modus kerze --helligkeit 0.3`

### Feuer automatisch beim Einschalten starten (optional)
```
bash fantastic-frame/software/kaminfeuer/install.sh autostart kamin --tempo 0.3
```
Die Optionen am Ende (`--tempo`, `--helligkeit` …) kannst du frei wählen.
Ausschalten: `sudo systemctl disable --now kaminfeuer`

## Wenn etwas nicht klappt

| Problem | Lösung |
|---|---|
| `ssh: Could not resolve hostname fanbox.local` | 2 Minuten länger warten. Sonst im Router nachsehen, welche IP-Adresse „fanbox“ hat, und dann `ssh rene@192.168.x.x` verwenden. |
| Ring bleibt dunkel | **DIN** statt DOUT verwendet? 5V und GND richtig? Das Kabel muss am **Eingang** des Rings hängen. |
| Farben vertauscht (beim Test kommt grün statt rot) | `--farbfolge RGB` anhängen |
| Einzelne LEDs flackern falsch oder bunt | Das Signal des Pi hat 3,3 V, manche Ringe erwarten 5 V. Erst `--helligkeit 0.3` probieren. Hilft das nicht, gibt es einen kleinen Pegelwandler (Steckmodul, ca. 3 €). Sag mir Bescheid. |
| „LED-Ring nicht erreichbar“ | `install.sh` erneut ausführen und mit `sudo reboot` neu starten. |

## Ausblick: echter Kamin mit Geräusch

Für Kaminknistern braucht der Pi Zero einen **Lautsprecher-Ausgang**, denn er hat keinen Kopfhöreranschluss. Möglich sind:
- ein kleiner **I2S-Verstärker** (z. B. MAX98357A) mit Lautsprecher, sauber und fest eingebaut
- eine **USB-Soundkarte** oder ein **Bluetooth-Lautsprecher**, am einfachsten zum Ausprobieren

Dazu kommen ein oder mehrere **LED-Ringe oder LED-Streifen** hinter einer Milchglas-Scheibe, für einen großflächigeren Flammeneffekt. Das planen wir gern als eigenes kleines Projekt.
