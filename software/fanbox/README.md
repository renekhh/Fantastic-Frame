# Fanbox – das Hauptprogramm (Etappe 2, Version 0.1)

**Ein** Programm für alles, das automatisch beim Einschalten startet:
- **LED-Ring:** Kamin, Kerze, Glut, Farbe, Atmen, Aus; Helligkeit und Tempo live vom iPhone
- **Kamera:** Livestream und Foto auf Knopfdruck. Die Kamera läuft **nur, wenn sie gebraucht wird**.
- **Radar:** erkennt eine Person → **kurzes Video** (inkl. 2 s *vor* dem Auslösen) + schärfstes Foto → Ereignis → **Push aufs iPhone (ntfy)** mit Foto; das Video liegt in der App unter „Ereignisse“. Kein Ton, nie.
- **Aufnahme-Anzeige:** Solange die Kamera läuft, **pulsiert der Ring rot**. Das hat Vorrang vor jedem Effekt, ist nur dimmbar und nicht abschaltbar.
- **Web-App** für iPhone und Mac, auch als App-Symbol auf dem Home-Bildschirm
- Zeitraffer (optional), automatisches Löschen alter Fotos, Status, Herunterfahren-Knopf

Es ersetzt die Einzelprogramme Kaminfeuer, Zeitraffer und Livestream. Die bleiben aber zum Testen erhalten.

---

## Installation (einmalig, ca. 10 Minuten)

Per SSH auf dem Pi:
```
cd ~/fantastic-frame && git pull && cd ~
bash fantastic-frame/software/fanbox/install.sh
```
Am Ende steht „FERTIG“. Ab jetzt startet die Fanbox bei jedem Einschalten von selbst.

## Web-App öffnen

Im Browser **`http://fanbox.local`** öffnen, ohne :Nummer. Klappt das nicht, nimm die IP-Adresse aus `hostname -I`, also `http://192.168.x.x`.

**Als App aufs iPhone holen:**
1. Die Adresse in **Safari** öffnen.
2. Unten auf **Teilen** (□↑) tippen und **„Zum Home-Bildschirm“** wählen.
3. Du hast jetzt ein **Iris-Symbol „Fanbox“**. Es öffnet sich ohne Browserleiste wie eine App.

Auf dem Mac geht das genauso mit Safari: Ablage → „Zum Dock hinzufügen“.

| Bereich | Was du dort machst |
|---|---|
| **Live** | Livestream starten/stoppen, **🎬 Video 10 s** (feste Länge, auch bei ausgeschalteter Überwachung, ohne Push), **Foto** (wird ohne Nachfrage direkt unter Ereignisse gespeichert; kurzer Hinweis mit „Ansehen“), Überwachung an/aus (Knopf antippen schaltet um), Bewegung testen |
| **Ereignisse** | alle Bewegungs-, Knopf- und Zeitraffer-Fotos; antippen öffnet sie groß in der App; **× oben rechts** verschiebt ein Foto ohne Rückfrage in den **Papierkorb** (mit „Rückgängig“). Im Papierkorb: ↺ = wiederherstellen, „Endgültig leeren“ |
| **Status** | Temperatur, WLAN, Speicher; **Radar-Reichweite (0,75–6 m) und Nachlaufzeit**; Push einrichten und testen; Zeitraffer; Herunterfahren |

## Push aufs iPhone (ntfy)

1. Im App Store die App **„ntfy“** laden.
2. In der Fanbox-App unter **Status → Push** steht dein **geheimer Kanal**, z. B. `fanbox-3f9a…`.
3. In ntfy auf **+** tippen, den Kanal eintragen und abonnieren.
4. In der Fanbox-App auf **„Test-Nachricht senden“** tippen. Auf dem iPhone kommt eine Mitteilung mit Foto.

**Datenschutz:** Das Foto läuft über den öffentlichen ntfy-Server. Nur wer den Kanalnamen kennt, kann es abrufen. Behandle ihn wie ein Passwort. Ohne Push: in der Konfigurationsdatei `"kanal": ""` eintragen.

## Was der LED-Ring anzeigt

| Ring | Bedeutung |
|---|---|
| gewählter Effekt (Kamin, Kerze …) | Ruhezustand |
| **rot, langsam pulsierend** | **Kamera läuft**: Livestream, Foto, Bewegungsvideo – und bei eingeschalteter Überwachung **dauerhaft** (Vorlauf, siehe `video.vorlauf_sekunden`) |
| kurz rot (ca. 1 s) bei ausgeschalteter Überwachung | Radar hat jemanden bemerkt, es wird **kein** Foto gemacht |

## Konfiguration

Die Datei `~/.config/fanbox/config.json` wird beim ersten Start angelegt. Ändern mit `nano ~/.config/fanbox/config.json`, danach `sudo systemctl restart fanbox`.

| Eintrag | Standard | Bedeutung |
|---|---|---|
| `geraetename` | Fanbox | Name in App und Push |
| `port` | 80 | Web-App-Port |
| `kamera.breite / hoehe / fps` | 1280 / 720 / 15 | Stream- und Fotoqualität |
| `radar.pause_sekunden` | 30 | Mindestabstand zwischen zwei Bewegungs-Ereignissen (und Push-Nachrichten) |
| `video.an` | true | false = nur ein Foto statt Video |
| `video.vorlauf_sekunden` | 2 | so viele Sekunden *vor* dem Radar-Signal sind im Video. Dafür läuft die Kamera (und das rote Licht), solange die Überwachung an ist. 0 = Kamera startet erst beim Radar-Signal |
| `video.nachlauf_sekunden` | 3 | Video läuft weiter, bis so lange niemand mehr da ist |
| `video.max_sekunden` | 60 | Höchstlänge eines Videos |
| `video.fps / breite` | 10 / 960 | Bilder pro Sekunde und Breite des MP4-Videos |
| `speicherdauer_tage` | 7 | ältere Fotos werden gelöscht |
| `zeitraffer_minuten` | 0 | 0 = aus, sonst Foto alle X Minuten |
| `papierkorb.max_mb` / `papierkorb.min_frei_gb` | 500 / 1.0 | Papierkorb wird automatisch geleert (älteste zuerst), wenn er größer als 500 MB ist oder weniger als 1 GB frei ist |
| `ntfy.kanal` | zufällig | geheimer Push-Kanal |
| `token` | leer | Passwort für die API; ab Etappe 3 für den Zugriff von unterwegs |

## Nützliche Befehle

| Befehl | Wirkung |
|---|---|
| `journalctl -u fanbox -f` | Live-Protokoll, z. B. bei Problemen (Strg + C beendet die Anzeige) |
| `sudo systemctl restart fanbox` | neu starten |
| `sudo systemctl stop fanbox` | stoppen, z. B. um Testprogramme zu nutzen |
| `bash fantastic-frame/software/fanbox/install.sh aus` | Autostart aus |

## Häufige Probleme

| Problem | Lösung |
|---|---|
| `fanbox.local` nicht erreichbar | IP-Adresse aus `hostname -I` nehmen. Auf dem Mac in Chrome: Systemeinstellungen → Datenschutz → **Lokales Netzwerk** → Chrome erlauben. Oder Safari nutzen. |
| Live bleibt schwarz | Läuft noch ein anderes Kamera-Programm (Zeitraffer, Livestream, Kameratest)? Beenden. Dann `journalctl -u fanbox -f` ansehen. |
| Ring dunkel | Steckverbindung an Pin 2/6/19 prüfen; Status → „LED-Ring“ |
| Radar „nicht gefunden“ | Steckverbindung an Pin 4/9/11 prüfen |
| keine Push-Nachricht | Status → Push testen; Kanal in ntfy genau gleich geschrieben? Hat die Fanbox Internet? |

## Am PC ausprobieren (ohne Pi)
```
python3 software/fanbox/app.py --sim --port 8080
```
Dann `http://localhost:8080` öffnen. Die Kamera zeigt ein Testbild, das Radar löst über „Bewegung testen“ aus, und es wird nichts gepusht.
Tests: `python3 -m pytest -q software/fanbox/tests`

---

## API (für Etappe 3: Claude/MCP und eine spätere iPhone-App)

Alle Antworten sind JSON. Ist ein `token` gesetzt: Header `X-Token: …` oder `?token=…`.

| Methode | Pfad | Inhalt |
|---|---|---|
| GET | `/api/status` | Gerät, Version, Überwachung an/aus, Aufnahme läuft, Radar, LED, Push, Temperatur, WLAN, Speicher |
| GET | `/api/snapshot` | aktuelles Foto (JPEG), wird nicht gespeichert |
| POST | `/api/photo` | Foto machen **und** als Ereignis `foto` speichern; Antwort: Ereignis |
| GET | `/stream.mjpg` | Livestream (MJPEG) |
| GET | `/api/events` | Liste der Ereignisse `{id, typ: bewegung\|zeitraffer, zeit, foto}` (neueste zuerst) |
| GET | `/api/events/{id}.jpg` | Foto zu einem Ereignis |
| POST | `/api/video` | Video auf Knopfdruck, Body `{"sekunden": 10}`; 409 wenn schon eins läuft |
| GET | `/api/radar/live` | Live-Messwerte des Radars: Stärke je Entfernungsstufe (Bewegung/ruhend), Abstände, Zustand |
| POST | `/api/update` | wie `pi update`: neueste Version holen, bei Änderung automatisch neu starten |
| POST | `/api/restart` | Fanbox-Programm neu starten (wie `pi neustart`) |
| GET | `/api/events/{id}.mp4` | Video zu einem Ereignis (falls `video: true`; `"laeuft"` = wird noch aufgenommen) |
| POST | `/api/arm`, `/api/disarm` | Überwachung an/aus |
| GET/POST | `/api/led` | `{effekt, helligkeit 0–1, tempo 0–1, farbe "#rrggbb"}` |
| POST | `/api/led/presets` | `{name}` speichern, `{name, loeschen: true}` löschen |
| POST | `/api/events/delete` | `{id}` – Ereignis in den Papierkorb verschieben |
| GET | `/api/trash`, `/api/trash/{id}.jpg` | Papierkorb-Inhalt |
| POST | `/api/trash/restore` `{id}`, `/api/trash/empty` | wiederherstellen / endgültig leeren |
| GET/POST | `/api/radar` | `{reichweite_m 0.75–6, nachlauf_s}` lesen/setzen (seriell über TX/RX, Pin 8/10) |
| POST | `/api/events/trigger` | `{type: motion\|recording_start}`, zum Testen |
| POST | `/api/notify/test` | Test-Push |
| POST | `/api/config` | `{zeitraffer_minuten, speicherdauer_tage}` |
| POST | `/api/shutdown` | `{bestaetigt: true}` |
| GET | `/api/live` | Live-Updates (Server-Sent Events: `status`, `ring`, `ereignis`, `radar`) |

## Noch nicht enthalten (nächste Schritte laut `prompts/02-firmware.md`)
- **Messe-Modus:** eigener WLAN-Hotspot, Captive Portal, QR-Codes, Besucher-PIN, Demo-Modus
- **Stromausfall-Schutz:** schreibgeschütztes System (Overlay-Dateisystem), Reserve-SD-Karte
- **iOS-Kurzbefehle/Siri**, sichere Updates mit Rollback, Live-Entfernung und Empfindlichkeit je Zone per Radar-UART
- Push als **Web-Push** ohne ntfy: braucht HTTPS, kommt mit Etappe 3

Hinweis: Statt WebSocket (wie im Prompt vorgesehen) nutzt die App **Server-Sent Events**. Das ist ohne zusätzliche Bibliotheken auf dem Pi möglich, reicht für Live-Vorschau und Status, und Licht-Änderungen gehen per kurzem POST (< 100 ms). Der Reiter „Licht“ ist aus der Oberfläche entfernt; die Aufnahme-LED läuft mit den gespeicherten Einstellungen weiter, die API `/api/led…` gibt es noch.
