# Etappe 2 – Firmware (Software auf dem Gerät)

> Voraussetzung: `00-kontext.md` + **Zusammenfassung aus Etappe 1** davor einfügen.
> Empfehlung: Diese Etappe mit **Claude Code** direkt in diesem Repository ausführen,
> damit der Code gleich als Dateien entsteht und getestet werden kann.

---

## Aufgabe dieser Etappe
Schreibe die komplette Firmware für die in Etappe 1 gewählte Hardware – so, dass ich
**ohne Programmier-Kenntnisse** das Gerät in Betrieb nehmen kann.

## Anforderungen an die Bedienung (für mich als Laien)
- **Kein Installieren von Entwicklungsumgebungen nötig**, wenn vermeidbar:
  - Firmware wird automatisch per **GitHub Actions** gebaut.
  - Aufspielen über den **Browser** (z. B. ESP Web Tools / "Web-Flasher"-Seite) bzw. per
    fertigem SD-Karten-Image (bei Raspberry Pi).
- **WLAN-Einrichtung ohne Code**: Gerät öffnet beim ersten Start ein eigenes WLAN
  (Captive Portal) oder per Bluetooth/App – ich wähle mein WLAN und gebe das Passwort ein.
- **Status-/Aufnahme-LED** zeigt, was das Gerät gerade tut (Tabelle: Farbe/Blinkmuster → Bedeutung).
  Die LED leuchtet bei jeder Aufnahme und jedem Stream; dimmbar, aber **nicht abschaltbar**
  (Mindesthelligkeit gut sichtbar). Ohne erkannte LED keine Aufnahme (falls technisch prüfbar).
- Reset auf Werkseinstellungen per Taster.

## Funktionen
1. Foto auf Abruf (JPEG), Auflösung einstellbar
2. Videostream (MJPEG o. ä.) – nur bei Bedarf aktiv
3. Bewegungserkennung per PIR → Foto → auf microSD speichern (+ optional Upload, Etappe 3)
5. Scharf/unscharf, Zeitpläne, automatische Löschung alter Bilder nach X Tagen
6. Statuswerte: Stromquelle/Akku, WLAN-Signal, freier Speicher, Firmware-Version, Laufzeit
7. **Lokale API** (REST, mit Token-Schutz):
   `/snapshot`, `/stream`, `/status`, `/events`, `/events/{id}/image`,
   `/arm`, `/disarm`, `/led`, `/config`
8. **Vorbereitet für die Cloud** (Etappe 3): ausgehende verschlüsselte Verbindung
   (MQTT über TLS oder WebSocket) bzw. Fernzugriff gemäß Etappe 3
9. **Sichere Updates (OTA)** mit Rollback
10. Energiesparmodus für Phase 2 (Akku), per Konfiguration zuschaltbar

## Licht-Steuerung per App (Tempo, Helligkeit, Effekte)
Der LED-Ring (16× WS2812B an Pin 19 / GPIO10 = SPI MOSI) zeigt im Ruhezustand einen
Stimmungs-Effekt und ist gleichzeitig die **Aufnahme-Anzeige**. Ich will ihn vom Handy aus
live einstellen; jede Änderung soll sofort (< 100 ms spürbar, ohne Flackern) am Pi wirken.

**Aufbauen auf dem vorhandenen Code:** `software/kaminfeuer/kaminfeuer.py` (SPI-Ansteuerung,
Modi `kamin|kerze|glut`, `--tempo`, `--helligkeit`, `--vorschau`). Die Effekt-Logik von dort
wiederverwenden, nicht neu schreiben.

- **Ein einziger LED-Dienst** besitzt den Ring (nur ein Prozess darf auf SPI schreiben).
  Render-Loop mit fester Framerate; Parameter-Änderungen werden weich übernommen.
- **Web-UI** (mobile first, dunkel, große Touch-Elemente), vom Pi selbst ausgeliefert,
  ohne Internet und ohne Build-Schritt (eine HTML/JS-Datei):
  - Effekt-Kacheln: Kamin, Kerze, Glut, statische Farbe, Atmen; neue Effekte als Plugin-Klasse
  - Slider Helligkeit und Tempo, Farbwahl, effektspezifische Parameter
  - Presets speichern/abrufen; Live-Vorschau des Rings (16 Punkte im Kreis)
  - Statusanzeige: verbunden, aktueller Effekt, Aufnahme aktiv ja/nein
- **Echtzeit per WebSocket**, zusätzlich REST: `GET/POST /led` (Effekt, Helligkeit, Tempo,
  Farbe), `/led/presets`. Dieselbe API nutzt später der MCP-Server (Etappe 3).
- **Prioritäten:** Aufnahme-Anzeige > manuelle Einstellung > Automatik/Zeitplan.
  - Bei Radar-Auslösung, Foto oder Stream schaltet der Ring **sofort** auf die Aufnahme-Anzeige
    (eigenes, klar erkennbares Muster) und kehrt danach zum vorherigen Effekt zurück.
  - Die Aufnahme-Anzeige ist **nur dimmbar, nicht abschaltbar**; Mindesthelligkeit fest im Code
    (nicht per API/Config änderbar) – § 8 TDDDG.
- **Ereignis-Schnittstelle** `POST /events/trigger` (`{"type": "motion|recording_start|recording_end"}`)
  plus Test-Buttons in der UI, damit sich alles schon **ohne Kamera** ausprobieren lässt.
- **Schlank für den Pi Zero 2 WH (512 MB RAM):** wenige Abhängigkeiten, geringe CPU-Last,
  damit Kamera und Radar daneben genug Luft haben.
- Einstellungen und Presets als JSON speichern und beim Start laden; Autostart per systemd
  (ersetzt den bisherigen Kaminfeuer-Autostart).
- Simulationsmodus ohne Hardware (wie `--vorschau`), damit die UI am PC testbar ist.
- **Config-Datei** (z. B. `/etc/fanbox/config.json`) für alles Gerätespezifische: Anzahl LEDs,
  Pin/SPI-Gerät, Farbfolge, Gerätename, Kanalname für Push. Nichts davon fest im Code.
- **Gerätename im WLAN per mDNS** (Standard `fanbox.local`, aus der Config), damit später
  mehrere Rahmen im selben Netz unterscheidbar sind und von einer App gefunden werden.
- **Eine Oberfläche für iPhone und Mac** (responsive): auf dem iPhone einspaltig, auf dem
  Mac mit Live-Vorschau, Effekten und Foto-Galerie nebeneinander.

## iPhone (Hauptgerät) und Mac
- **Als Home-Bildschirm-App nutzbar** (Safari → Teilen → „Zum Home-Bildschirm“):
  Web-App-Manifest, `apple-touch-icon`, Vollbild (`display: standalone`,
  `apple-mobile-web-app-capable`), `viewport-fit=cover` mit Safe-Area-Abständen für
  Notch/Dynamic Island, Touch-Flächen ≥ 44 pt, kein Hover nötig.
  Auf dem Mac genauso als Safari-Web-App im Dock nutzbar.
- **Push über ntfy** (iOS-App „ntfy“): bei Bewegung Nachricht „Bewegung erkannt“ mit Foto
  als Anhang. Kanalname zufällig und geheim (wirkt wie ein Passwort), in der Config.
  Anleitung für mich: ntfy installieren, Kanal abonnieren, Test-Push aus der Web-App.
- **Kurzbefehle/Siri:** fertige iOS-Kurzbefehle (per Link installierbar) mit „Inhalte von
  URL abrufen“ auf die lokale API, z. B. „Kamin an“ (Kamin, 40 %), „Licht aus“ (nur Effekt
  aus, Aufnahme-Anzeige bleibt!), „Fanbox Foto“. Als Widget und Siri-Befehl nutzbar.
- **Von unterwegs:** Zugriff über Tailscale (iOS-/macOS-App) – Details in Etappe 3.

## Messe-Modus (Betrieb ohne fremdes WLAN)
Die Fanbox soll auf einer Messe ohne Internet und ohne Messe-WLAN laufen; Strom kommt
aus der Steckdose (vorhandenes Netzteil 5 V / 3 A).
- **Eigener WLAN-Hotspot:** Findet die Fanbox beim Start kein bekanntes WLAN, öffnet sie
  automatisch ein eigenes WLAN (z. B. „Fanbox“, WPA2-Passwort aus der Config) – mit
  NetworkManager (`nmcli`, Raspberry Pi OS Bookworm). Web-App dann unter `http://192.168.4.1`
  und `fanbox.local`. Zusätzlich in der App manuell umschaltbar (Heim-WLAN ↔ Hotspot).
- **Captive Portal:** Nach dem Verbinden öffnet sich die Web-App auf dem iPhone automatisch.
- **QR-Codes** generieren (zum Ausdrucken für den Stand): einer zum WLAN-Beitritt, einer zum
  Öffnen der App.
- **Funkkanal wählbar** (2,4 GHz, Kanal 1/6/11), da Messen funktechnisch stark belegt sind.
- **Besucher-Modus:** Besucher dürfen Effekte ausprobieren, aber keine Fotos sehen und nichts
  dauerhaft verstellen. Volle Steuerung nur mit **PIN**.
- **Demo-Modus (Datenschutz):** Kamerabild nur live in der App, **nichts speichern, nichts
  versenden**. Aufnahme-Anzeige bleibt aktiv. Vorlage für ein Hinweisschild am Stand
  („Hier läuft eine Kamera-Demo, es wird nichts gespeichert“) mitliefern.
- **Ohne Internet kein ntfy:** Bewegungen dann live in der Web-App anzeigen statt per Push.

## Stromausfall-sicher
Auf Messen wird der Strom oft ohne Vorwarnung abgeschaltet. Die Fanbox muss jedes Ausstecken
überstehen und danach von selbst wieder starten.
- **System schreibgeschützt** (Overlay-Dateisystem, `raspi-config` → Overlay FS); Fotos,
  Einstellungen und Presets auf einem eigenen, robusten Bereich (eigene Partition, sicher
  schreiben: temporäre Datei + atomares Umbenennen).
- Ein-/Ausschalten des Schreibschutzes für Updates einfach erklären (oder per Skript).
- **„Herunterfahren“-Knopf in der App** (mit Bestätigung).
- **Anleitung für eine Reserve-SD-Karte** mit fertigem Image (Image erstellen, auf zweite Karte
  schreiben, im Notfall tauschen).
- Der Akku-Energiesparmodus (Funktion 10) hat für Messe und Steckdosenbetrieb keine Priorität.

## Lieferumfang
- Projektstruktur als Baum, danach **alle Dateien vollständig**
- Begründung der Technik (ESP-IDF / Arduino / PlatformIO / ESPHome / Linux+Python)
  mit Blick auf **Einfachheit für mich** und gute Wartbarkeit
- GitHub-Actions-Workflow zum automatischen Bauen
- Web-Flasher-Seite (bzw. Image-Anleitung)
- **Inbetriebnahme-Anleitung für Laien**: flashen → WLAN einrichten → erstes Foto im Browser
- **Testanleitung**: Jede Funktion einzeln ausprobieren (Browser-Adresse eingeben, was
  sollte ich sehen?)
- Fehlerbehebung: die 10 häufigsten Probleme und ihre Lösung

## Fertig, wenn …
- [ ] Firmware baut automatisch fehlerfrei
- [ ] Ich kann das Gerät über den Browser flashen und ins WLAN bringen
- [ ] Foto, Stream, Bewegung, LED und Status funktionieren über die lokale API
- [ ] Zusammenfassung "API-Beschreibung für Etappe 3" (Endpunkte, Datenformate, Auth)
