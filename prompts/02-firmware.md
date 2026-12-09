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
