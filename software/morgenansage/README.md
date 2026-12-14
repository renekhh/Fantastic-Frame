# Morgen-Ansage – Bad-Rahmen mit Star-Wars-Stimme

Du betrittst morgens das Bad, der Radar im Rahmen merkt es, und der alte Lautsprecher sagt
Wetter, Termine und Geburtstage an: als **Darth Vader**, **Stormtrooper** oder **Yoda**
(im Stil, mit Klangeffekten), jeden Tag eine andere Figur.

```
Mac mini (läuft immer)                            Bad-Rahmen (ESP32)
──────────────────────                            ──────────────────
ab 4 Uhr alle 30 Minuten:                         Radar: Bewegung!
 Wetter Hamburg (Open-Meteo)                       → fragt den Mac: „/bereit?“
 + Termine (Google, Outlook über Kalender-App)     → „ja“: holt /morgen.wav
 + Geburtstage (Kontakte)                          → spielt über MAX98357A
 → Text → Stimme (say) → Effekt (SoX)             einmal pro Tag, nur 5:00–10:30
 → ansage.wav, Webserver Port 8765
```

| Ordner | Inhalt |
|---|---|
| `hub/morgenansage.py` | Programm für den Mac (Text, Stimme, Effekte, Webserver) |
| `hub/install_mac.sh` | bereitet den Mac vor; `start` schaltet den Dienst erst ein, wenn die Hardware fertig ist |
| `hub/einstellungen.beispiel.json` | Vorlage für eigene Einstellungen |
| `esp32/morgenansage/morgenansage.ino` | Programm für den ESP32 |
| `tests/` | automatische Tests (`python3 -m pytest tests`) |

## Teile

| Teil | Herkunft |
|---|---|
| ESP32-DevKit (Joy-IT NodeMCU ESP32, USB-C, Reichelt) | neu |
| MAX98357A I2S-Verstärker | neu |
| Lautsprecher 4 Ω, 3 W (im geschlossenen Gehäuse) | alter Rahmen |
| Radar WT4101A-C04 (5,8 GHz, 4–12 V, Ausgang 3,3 V) | alter Rahmen, ausgelötet |
| USB-C-Netzteil 5 V / 2 A + USB-C-Kabel **mit Daten** | |

## Verkabelung

| Von | An ESP32 |
|---|---|
| Radar **V** | **5V** (auf manchen Boards „VIN“) |
| Radar **G** | **GND** |
| Radar **O** | **GPIO 27** (Aufdruck „27“ oder „D27“) |
| Radar **I** | frei lassen |
| MAX98357A **VIN** | **5V** |
| MAX98357A **GND** | **GND** |
| MAX98357A **BCLK** | **GPIO 26** |
| MAX98357A **LRC** | **GPIO 25** |
| MAX98357A **DIN** | **GPIO 22** |
| MAX98357A **GAIN**, **SD** | frei lassen |
| Lautsprecher | an **+** und **−** des MAX98357A (Schraubklemme) |

Zwei Bauteile an 5V und GND: am besten mit einer WAGO-Klemme verteilen.

## Teil 1: Mac mini einrichten (einmalig)

1. **Kalender verbinden:** Systemeinstellungen → **Internetaccounts** → **Google** hinzufügen
   (Kalender und Kontakte an), dann **Microsoft Exchange** bzw. **Outlook.com** (Kalender an).
   In der App **Kalender** prüfen, ob die Termine erscheinen.
   Geburtstage: Kalender → Einstellungen → Allgemein → **„Geburtstagskalender einblenden“**.
2. **Nicht einschlafen:** Systemeinstellungen → **Energie** →
   „Automatischen Ruhezustand verhindern, wenn das Display ausgeschaltet ist“ **an**.
3. **Bessere Stimme laden:** Systemeinstellungen → Bedienungshilfen → Gesprochene Inhalte →
   Systemstimme → **Stimmen verwalten** → Deutsch → **Markus** (oder Yannick) laden.
4. **Homebrew** (falls `brew --version` im Terminal einen Fehler zeigt):

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

5. **Projekt auf den Mac holen:**

```bash
git clone -b claude/eager-mccarthy-b06sh5 https://github.com/renekhh/fantastic-frame.git ~/fantastic-frame
```

6. **Einstellungen anlegen** (Stimme Markus, Wetter Hamburg):

```bash
cp ~/fantastic-frame/software/morgenansage/hub/einstellungen.beispiel.json ~/fantastic-frame/software/morgenansage/hub/einstellungen.json
```

7. **Einrichten.** macOS fragt nach dem **Kalender** → **Erlauben**, und evtl. ob Python
   **eingehende Verbindungen** annehmen darf → **Erlauben**:

```bash
bash ~/fantastic-frame/software/morgenansage/hub/install_mac.sh
```

Das startet noch **keinen Dienst**, sondern bereitet nur vor.

**Erst wenn der ESP32 fertig ist** (Teil 2), den Dienst mit Autostart einschalten:

```bash
bash ~/fantastic-frame/software/morgenansage/hub/install_mac.sh start
```

**Erfolg:** Am Ende stehen die Texte für alle Figuren mit deinen echten Terminen im Terminal.

**Probehören** (baut die Ansage und spielt sie am Mac ab, ohne ESP32):

```bash
~/fantastic-frame/software/morgenansage/hub/.venv/bin/python ~/fantastic-frame/software/morgenansage/hub/morgenansage.py --test vader
```

Statt `vader` geht auch `trooper`, `yoda` oder `normal`.

## Teil 2: ESP32 bespielen

1. **Arduino IDE** installieren (arduino.cc → Software).
2. Arduino IDE → Einstellungen → „Zusätzliche Boardverwalter-URLs“:
   `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
3. Werkzeuge → Board → Boardverwalter → **esp32** (von Espressif) installieren.
4. `esp32/morgenansage/morgenansage.ino` öffnen. Oben im Kasten **„HIER ANPASSEN“** eintragen:
   - WLAN-Name und Passwort
   - **HUB** = lokaler Name des Macs: Systemeinstellungen → Allgemein → Freigaben →
     ganz unten „Lokaler Hostname“, z. B. `Renes-Mac-mini.local`
5. Werkzeuge → Board → **ESP32 Dev Module**, Port auswählen (USB-Kabel), **Hochladen** (Pfeil).
6. Werkzeuge → **Serieller Monitor**, 115200 Baud: zeigt, was der ESP32 tut.

**Erfolg:** „WLAN: … ok“, dann „Bereit. Warte auf Bewegung …“. Die blaue LED leuchtet,
wenn der Radar Bewegung sieht. Die **BOOT-Taste** spielt die Ansage sofort ab (zum Testen).

## Benutzen und Testen

| Im Browser am Mac | Wirkung |
|---|---|
| `http://localhost:8765/status` | Was ist gebaut, welche Figur, schon gespielt? |
| `http://localhost:8765/neu` | Ansage sofort neu bauen |
| `http://localhost:8765/ansage.wav` | Ansage anhören |
| `http://localhost:8765/zuruecksetzen` | „heute schon gespielt“ vergessen (nochmal testen) |

Log: `tail -f ~/Library/Logs/morgenansage.log` · Autostart aus: `bash install_mac.sh aus`

**Nach Änderungen** (z. B. neue Version aus dem Repo):

```bash
cd ~/fantastic-frame && git pull && bash software/morgenansage/hub/install_mac.sh start
```

## Einstellungen (`hub/einstellungen.json`)

| Feld | Bedeutung |
|---|---|
| `figur` | `zufall` (jeden Tag eine), `vader`, `trooper`, `yoda`, `normal` |
| `stimme`, `stimme_pro_figur` | macOS-Stimme, z. B. `Markus`; Liste: `say -v '?' \| grep de_` |
| `fenster_von`, `fenster_bis` | nur in dieser Zeit wird abgespielt, einmal pro Tag |
| `kalender_ignorieren` | Kalendernamen, die nicht vorgelesen werden |
| `breite`, `laenge` | Ort fürs Wetter (Hamburg ist voreingestellt) |

Die Klangeffekte stehen in `morgenansage.py` unter `EFFEKTE` (SoX-Befehle).

## Grenzen

- Die Stimmen klingen **im Stil** der Figuren und nicht wie die Originale. Die eingebaute
  Mac-Stimme plus Effekte kommt nur begrenzt heran. Deutlich näher kommen KI-Stimmen
  mit Stilbeschreibung, ohne echte Stimmen nachzubilden (siehe Projekt-Chat).
- Nur abspielen, **kein Mikrofon**.
- Den Rahmen nicht in den Spritzbereich der Dusche hängen.
