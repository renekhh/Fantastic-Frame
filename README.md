# Fantastic Frame Fanbox – Kamera-Rahmen mit Claude-Steuerung

Projektbeschreibung und Übersicht · Stand: 04.12.2026

## Worum geht es?

Die **Fantastic Frame Fanbox** ist ein Bilderrahmen. Bisher steckten darin ein Lautsprecher und 4 Batterien. Die alte Elektronik fliegt komplett raus. Aus der Fanbox wird ein **Kamera-Bilderrahmen**:

- **Motiv:** Eine **bedruckte Acrylplatte** (2 mm, UV-Druck) zeigt ein Auge, z. B. eine Iris-Fotografie. Die **Kamera schaut durch die Pupille**.
- **Bewegungsmelder:** Ein **Radarsensor** erkennt Bewegung und Anwesenheit durch das Bild hindurch. Bei Bewegung macht die Kamera ein Foto und schickt es aufs Handy.
- **Aufnahme-Anzeige:** Ein **LED-Ring** um die Pupille leuchtet, sobald die Kamera aufnimmt oder streamt. Er ist dimmbar, aber nicht abschaltbar.
- **Steuerung aus Claude:** Über **MCP** sagst du z. B. „Mach ein Foto“, „Gab es heute Bewegung?“ oder „Gib mir den Livestream-Link“. Das geht lokal im Heimnetz und von unterwegs.
- **Einsatz:** zunächst **privat**. Später vielleicht Geräte für Freunde, langfristig eine Serienfertigung.

## Hardware (Etappe 1, entschieden)

| Bauteil | Wahl |
|---|---|
| Computer | Raspberry Pi Zero 2 WH |
| Kamera | Raspberry Pi Camera Module 3 **Wide** (120°, nur Tagbetrieb; Nachtsicht später möglich) |
| Bewegungssensor | Radar HLK-LD2410C (24 GHz) |
| Aufnahme-LED | WS2812B-Ring, 16 LEDs, Ø 48 mm |
| Strom | Micro-USB-Netzteil 5 V / 3 A |
| Montage | **ohne Löten**: gesteckt, mit WAGO-Klemmen, 3D-gedruckte Halter auf den vorhandenen Schraubpunkten |

## Stand

| Etappe | Inhalt | Status |
|---|---|---|
| 1 | Bauteile, Einkaufsliste, Druckteile, Druckvorlage, Bauanleitung | ✅ fertig, Teile bestellt, Druck bei Andi |
| 2 | Software auf dem Pi: Fanbox-Programm + Web-App (Kamera, Stream, Radar, LED, Push) | 🟡 Version 0.1 fertig (`software/fanbox/`); Messe-Modus & Schreibschutz folgen |
| 3 | MCP-Server: Steuerung aus Claude, lokal und von unterwegs | offen |
| 4 | Kleinserie für Freunde, Weg zum Hersteller | später, optional |

## Wo finde ich was?

| Was | Datei / Ordner |
|---|---|
| **Diese Projektbeschreibung** | `README.md` (hier) |
| **Einkaufsliste** | [`ergebnisse/etappe-1/EINKAUFSLISTE.md`](ergebnisse/etappe-1/EINKAUFSLISTE.md) |
| **Bauanleitung, Verkabelung, Druckeinstellungen** | [`ergebnisse/etappe-1/README.md`](ergebnisse/etappe-1/README.md) |
| **Druckpaket für Andi** (ZIP) | `cad/druckpaket/druckpaket_fanbox_andreas.zip` |
| Druckteile (STL/STEP/3MF) und deren Quellcode | `cad/halterungen/` |
| Druckvorlage für die Acrylplatte (SVG/PDF) | `cad/druckvorlage/` |
| Analyse des Rahmens (Maße, Schnittbilder) | [`cad/analyse/ANALYSE.md`](cad/analyse/ANALYSE.md) |
| STEP-Datei des Rahmens | `cad/00_fantastic_frame-20260423.zip` |
| **Fanbox-Hauptprogramm + Web-App (Etappe 2)** | [`software/fanbox/`](software/fanbox/README.md) |
| **Morgen-Ansage** (Bad-Rahmen: ESP32 + alter Radar/Lautsprecher, Mac als Hub, Star-Wars-Stimmen) | [`software/morgenansage/`](software/morgenansage/README.md) |
| **Kaminfeuer-Test** (LED-Ring flackert, ohne Kamera) | [`software/kaminfeuer/`](software/kaminfeuer/README.md) |
| Die Prompts für alle Etappen | [`prompts/`](prompts/README.md) |
