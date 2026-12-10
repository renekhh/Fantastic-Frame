# Übergabe: Fantastic Frame Fanbox – Kamera-Rahmen (Stand 09.12.2026)

> Diese Datei an einen neuen Chat geben (oder dort sagen: „Lies zuerst `UEBERGABE.md` im Repo
> github.com/renekhh/fantastic-frame, Branch `claude/youthful-mendel-1t954s`“).

## Wer ich bin / wie du mit mir arbeitest
- **Keine Elektronik-Kenntnisse, wenig Programmiererfahrung.** Alles Schritt für Schritt erklären,
  Befehle zum Kopieren, jeweils sagen, woran man Erfolg erkennt.
- **Sprache:** Deutsch.
- **Montage:** möglichst stecken; Löten vermeiden. Ich habe eine **Crimpzange (SN-28B) und Dupont-Stecker**
  und kann damit inzwischen Jumper-Buchsen selbst crimpen. WAGO-221-Klemmen sind vorhanden.
- 3D-Druck macht **Andi** (Druckpaket siehe unten). Eigener Drucker: Bambu Lab X1 Carbon.
- Werkzeug: Schraubendreher; Lötkolben nur leihweise.

## Projektziel
Die **Fantastic Frame Fanbox** (Bilderrahmen 250,7 × 250,7 × ca. 49 mm, alte Elektronik komplett raus) wird zum
**Kamera-Bilderrahmen**:
- Motiv auf **2 mm Acrylplatte, UV-Druck** (eigene Erfahrung damit), mit doppelseitigem Klebeband auf die Front.
  Favorit: **Iris-Fotografie** – die **Kamera schaut durch die Pupille** (klares Fenster Ø 12 mm in Bildmitte).
- **Radar** (HLK-LD2410C) erkennt Bewegung durch das Bild → Foto → **Push-Nachricht aufs Handy**.
- **LED-Ring** um die Pupille = **Aufnahme-Anzeige** (Pflicht, dimmbar, nicht abschaltbar).
- Steuerung aus **Claude per MCP** (lokal + von unterwegs), MCP-Server soll direkt auf dem Pi laufen.
- Einsatz: **privat**; später evtl. Geräte für Freunde, langfristig Hersteller/Serie (Etappe 4).
- Recht: Kamera muss **erkennbar** bleiben (§ 8 TDDDG – getarnte Funkkameras verboten), **kein Ton**
  (§ 201 StGB), nicht in Bad/Schlafzimmer (§ 201a StGB), Haushalt/Gäste informieren.
- **Kein Lautsprecher**, **keine Nachtsicht** (später nachrüstbar: Camera Module 3 Wide NoIR + 2× Waveshare
  Infrared LED Board (B)).

## Hardware (alles da, außer Kamera)
| Teil | Status |
|---|---|
| Raspberry Pi Zero 2 WH | ✅ läuft |
| Raspberry Pi **Camera Module 3 Wide** (normal, nicht NoIR) + Kabel „RASP CAM FPC 20“ (Standard–Mini, 200 mm) | ⏳ Galaxus, Lieferung angekündigt 8.–10.12. |
| Radar HLK-LD2410C (Stiftleiste vorgelötet) | ✅ da, noch nicht angeschlossen |
| LED-Ring 16× WS2812B, Ø 48/31,1 mm (TOPXCDZ, Amazon B0DZD9XC6V), Kabel mit JST-SM; Eingang = Seite „DI“ | ✅ angeschlossen, funktioniert |
| Netzteil Micro-USB 5 V / 3 A (NEUE DAWN), Kühlkörper, microSD (Samsung PRO Endurance), Jumper, WAGO | ✅ |

## Verkabelung (Pi Zero 2 WH, Pinnummern physisch)
| Anschluss | Pi-Pin |
|---|---|
| LED-Ring 5V (rot) / GND (weiß) / DI (grün) | **2 / 6 / 19** (GPIO10 = SPI MOSI) |
| Radar VCC / GND / OUT / TX / RX | **4 / 9 / 11** (GPIO17) / **10** (RXD) / **8** (TXD) |
| Kamera | CSI-Buchse |
| Strom | Buchse „PWR IN“ |
Grafik: `ergebnisse/etappe-1/pinbelegung.png`

## Pi-Setup (erledigt)
- Raspberry Pi OS **Lite 64-bit**, Hostname **`fanbox`**, SSH an, WLAN eingerichtet, Raspberry Pi Connect **nicht** aktiviert.
- Zugriff: `ssh <benutzer>@fanbox.local` (Benutzername wie im Imager gewählt).
- Repo geklont nach `~/fantastic-frame`; `software/kaminfeuer/install.sh` ausgeführt
  (SPI an, `core_freq=250`, `python3-spidev`).
- **Kaminfeuer-Test läuft** (`software/kaminfeuer/kaminfeuer.py`, Optionen `--modus kamin|kerze|glut`,
  `--tempo` (gefällt: langsamer, z. B. 0.3), `--helligkeit`, `--test`, `--vorschau`; Autostart via
  `install.sh autostart kamin --tempo 0.3`). Hatte einmal einen Wackelkontakt – Stecker neu gesteckt, geht.
- Herunterfahren: `sudo shutdown now`.

## Stand der Etappen
| Etappe | Inhalt | Status |
|---|---|---|
| 1 | Hardware, Einkaufsliste, Druckteile, Druckvorlage, Bauanleitung | ✅ fertig (`ergebnisse/etappe-1/`) |
| – | Kaminfeuer-Test mit LED-Ring | ✅ läuft |
| 2 | Kamera-Software auf dem Pi: Foto, Stream, Radar-Auslösung, LED-Anzeige, Push (z. B. ntfy/Telegram), **LED-Steuerung per Handy-App** (Tempo, Helligkeit, Effekte; Abschnitt „Licht-Steuerung per App“) | ⏭️ **als Nächstes** (`prompts/02-firmware.md`); LED-App kann schon vor der Kamera gebaut werden. Zielgeräte: **iPhone** (Home-Bildschirm-App, ntfy, Kurzbefehle) und Mac. Dazu **Messe-Modus** (eigener WLAN-Hotspot, Besucher-/Demo-Modus) und **stromausfallsicher** (Strom aus der Steckdose, wird auf Messen oft hart abgeschaltet) |
| 3 | MCP-Server (auf dem Pi) + Zugriff von unterwegs (z. B. Tailscale) | offen (`prompts/03-mcp-und-cloud.md`) |
| 4 | Kleinserie für Freunde, Weg zum Hersteller | später (`prompts/04-produkt.md`) |

## Offene Punkte
- **Kamera** abwarten (Galaxus). Danach Kamera an Pi testen.
- **Testteil** von Andi prüfen: Lochbilder Kamera (21 × 12,5, M2), Pi (M2,5), Radar-Tasche, Original-Schrauben,
  Passstift-Fenster. Danach druckt Andi den Rest. Bei Abweichung: Parameter in
  `cad/halterungen/src/fanbox_teile.py` ändern, `python cad/halterungen/src/fanbox_teile.py`, Kollisionscheck
  `cad/tools/kollision.py`, Druckpaket neu bauen.
- LED-Ring Maße am echten Teil nachmessen (sollte 48 / 31,1 mm sein).
- Waytronic-Radar aus der alten Fanbox: Typenbezeichnung für Etappe 4 klären.
- Repo ist **öffentlich** (inkl. STEP-Datei) – Nutzer wurde darauf hingewiesen; ggf. auf privat stellen.

## Wichtige Dateien im Repo
| Datei | Inhalt |
|---|---|
| `README.md` | Projektübersicht |
| `prompts/` | Prompts für Etappen 0–4 (`00-kontext.md` = gemeinsamer Kontext) |
| `ergebnisse/etappe-1/README.md`, `EINKAUFSLISTE.md`, `pinbelegung.png` | Bauanleitung, Teile, Pinbelegung |
| `cad/analyse/ANALYSE.md` | Rahmenmaße aus der STEP-Datei (Innenraum ca. 220 × 220 × 27 mm, Schraubdome, Öffnungen) |
| `cad/halterungen/` | Druckteile (STL/STEP/3MF) + parametrischer CadQuery-Code |
| `cad/druckvorlage/` | Druckvorlage für die Acrylplatte (SVG/PDF, Kamera-Fenster, LED-Zone, Weißmaske) |
| `cad/druckpaket/druckpaket_fanbox_andreas.zip` | Paket für Andi (STL, 3MF, Druckanleitung) |
| `software/kaminfeuer/` | LED-Flacker-Programm, Installer, Anleitung |
