#!/usr/bin/env python3
"""Morgen-Ansage: der Hub auf dem Mac.

Baut morgens eine Ansage (Wetter, Termine, Geburtstage) in der Stimme
von Darth Vader, einem Stormtrooper oder Yoda (im Stil, mit Effekten) und
stellt sie fuer den ESP32 im Bad bereit.

  python3 morgenansage.py --test vader   -> Ansage bauen und am Mac abspielen
  python3 morgenansage.py --text         -> nur den Text zeigen (alle Figuren)
  python3 morgenansage.py                -> Server starten (Autostart nutzt das)

Server-Adressen (Port 8765):
  /bereit       "ja", wenn heute noch keine Ansage lief und es Morgen ist
  /morgen.wav   die Ansage (zaehlt als "heute gespielt")
  /ansage.wav   die Ansage zum Anhoeren (zaehlt nicht)
  /neu          Ansage sofort neu bauen
  /zuruecksetzen  "heute gespielt" vergessen (zum Testen)
  /status       Zustand als JSON
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HIER = Path(__file__).resolve().parent
DATEN = Path.home() / "Library" / "Application Support" / "Morgenansage"

STANDARD = {
    "ort": "Hamburg",
    "breite": 53.55,
    "laenge": 9.99,
    "figur": "zufall",          # vader | trooper | yoda | normal | zufall
    "stimme": "Anna",           # macOS-Stimme, z. B. Markus, Yannick, Anna
    "stimme_pro_figur": {},     # z. B. {"vader": "Markus"}
    "fenster_von": "05:00",     # nur in diesem Zeitraum wird abgespielt
    "fenster_bis": "10:30",
    "neu_bauen_minuten": 30,
    "kalender_ignorieren": [],  # Kalendernamen, die nicht vorgelesen werden
    "port": 8765,
}

FIGUREN = ("vader", "trooper", "yoda", "normal")


def lade_einstellungen() -> dict:
    e = dict(STANDARD)
    datei = HIER / "einstellungen.json"
    if datei.exists():
        e.update(json.loads(datei.read_text(encoding="utf-8")))
    return e


# ---------------------------------------------------------------- Wetter

WETTER = {  # WMO-Wettercode -> Beschreibung
    0: "sonnig", 1: "überwiegend sonnig", 2: "teils bewölkt", 3: "bewölkt",
    45: "neblig", 48: "neblig mit Reif",
    51: "leichter Nieselregen", 53: "Nieselregen", 55: "starker Nieselregen",
    56: "gefrierender Nieselregen", 57: "gefrierender Nieselregen",
    61: "leichter Regen", 63: "Regen", 65: "starker Regen",
    66: "gefrierender Regen", 67: "gefrierender Regen",
    71: "leichter Schnee", 73: "Schnee", 75: "starker Schnee", 77: "Schneegriesel",
    80: "Regenschauer", 81: "Regenschauer", 82: "heftige Regenschauer",
    85: "Schneeschauer", 86: "heftige Schneeschauer",
    95: "Gewitter", 96: "Gewitter mit Hagel", 99: "Gewitter mit Hagel",
}


def hole_wetter(e: dict) -> dict | None:
    url = ("https://api.open-meteo.com/v1/forecast"
           f"?latitude={e['breite']}&longitude={e['laenge']}"
           "&daily=weather_code,temperature_2m_max,temperature_2m_min,"
           "precipitation_probability_max&timezone=Europe%2FBerlin&forecast_days=1")
    try:
        with urllib.request.urlopen(url, timeout=15) as r:
            d = json.load(r)["daily"]
        return {
            "text": WETTER.get(int(d["weather_code"][0]), "wechselhaft"),
            "min": round(d["temperature_2m_min"][0]),
            "max": round(d["temperature_2m_max"][0]),
            "regen": int(d["precipitation_probability_max"][0] or 0),
        }
    except Exception as fehler:  # kein Netz: Ansage ohne Wetter
        print(f"Wetter nicht erreichbar: {fehler}", flush=True)
        return None


# ---------------------------------------------------------------- Kalender

GEBURTSTAG_MUSTER = [
    re.compile(r"^Geburtstag(?: von|:|\s+-|\s+–)?\s+(.+)$", re.I),
    re.compile(r"^(.+?)\s+hat Geburtstag$", re.I),
    re.compile(r"^(.+?)(?:’s|'s)?\s*(?:-|–|:)?\s*Geburtstag$", re.I),
    re.compile(r"^(.+?)(?:’s|'s)\s+Birthday$", re.I),
    re.compile(r"^Birthday(?: of|:)?\s+(.+)$", re.I),
]


def name_aus_geburtstag(titel: str) -> str:
    titel = titel.strip()
    for muster in GEBURTSTAG_MUSTER:
        treffer = muster.match(titel)
        if treffer:
            return treffer.group(1).strip(" -–:")
    return titel


def hole_kalender(tag: dt.date, ignorieren: list[str]) -> tuple[list[dict], list[str]]:
    """Termine und Geburtstage von heute aus der Kalender-App des Macs.

    Liest alle Kalender, die in der Kalender-App eingerichtet sind
    (Google, Outlook, iCloud ...), plus den Geburtstagskalender der Kontakte.
    """
    try:
        import EventKit  # pyobjc-framework-EventKit
        from Foundation import NSDate, NSRunLoop
    except ImportError:
        print("Kalender: pyobjc fehlt (nur am Mac verfuegbar) -> ohne Termine", flush=True)
        return [], []

    store = EventKit.EKEventStore.alloc().init()
    antwort: dict = {}

    def fertig(erlaubt, _fehler):
        antwort["ok"] = bool(erlaubt)

    if hasattr(store, "requestFullAccessToEventsWithCompletion_"):  # macOS 14+
        store.requestFullAccessToEventsWithCompletion_(fertig)
    else:
        store.requestAccessToEntityType_completion_(EventKit.EKEntityTypeEvent, fertig)
    ende = time.time() + 120
    while "ok" not in antwort and time.time() < ende:
        NSRunLoop.currentRunLoop().runUntilDate_(NSDate.dateWithTimeIntervalSinceNow_(0.2))
    if not antwort.get("ok"):
        print("Kalender: kein Zugriff erlaubt (Systemeinstellungen -> Datenschutz -> Kalender)",
              flush=True)
        return [], []

    start = dt.datetime.combine(tag, dt.time.min)
    von = NSDate.dateWithTimeIntervalSince1970_(start.timestamp())
    bis = NSDate.dateWithTimeIntervalSince1970_((start + dt.timedelta(days=1)).timestamp())
    abfrage = store.predicateForEventsWithStartDate_endDate_calendars_(von, bis, None)

    termine, geburtstage = [], []
    for ev in store.eventsMatchingPredicate_(abfrage) or []:
        kal = ev.calendar()
        kal_name = str(kal.title() or "")
        if kal_name in ignorieren:
            continue
        titel = str(ev.title() or "").strip()
        ist_geburtstag = (kal.type() == EventKit.EKCalendarTypeBirthday
                          or re.search(r"geburtstag|birthday", kal_name, re.I))
        if ist_geburtstag:
            geburtstage.append(name_aus_geburtstag(titel))
            continue
        beginn = dt.datetime.fromtimestamp(ev.startDate().timeIntervalSince1970())
        termine.append({"titel": titel, "ganztags": bool(ev.isAllDay()),
                        "beginn": beginn.strftime("%H:%M")})
    return sortiere_termine(termine), eindeutig(geburtstage)


def sortiere_termine(termine: list[dict]) -> list[dict]:
    gesehen, ergebnis = set(), []
    for t in sorted(termine, key=lambda t: (not t["ganztags"], t["beginn"])):
        schluessel = (t["titel"].lower(), t["beginn"], t["ganztags"])
        if schluessel not in gesehen:
            gesehen.add(schluessel)
            ergebnis.append(t)
    return ergebnis


def eindeutig(namen: list[str]) -> list[str]:
    gesehen, ergebnis = set(), []
    for n in namen:
        if n and n.lower() not in gesehen:
            gesehen.add(n.lower())
            ergebnis.append(n)
    return ergebnis


# ---------------------------------------------------------------- Text

def uhrzeit(hhmm: str) -> str:
    h, m = (int(x) for x in hhmm.split(":"))
    return f"{h} Uhr" if m == 0 else f"{h} Uhr {m}"


def grad(zahl: int) -> str:
    return f"minus {abs(zahl)}" if zahl < 0 else str(zahl)


def aufzaehlung(namen: list[str]) -> str:
    return namen[0] if len(namen) == 1 else ", ".join(namen[:-1]) + " und " + namen[-1]


def baue_text(figur: str, wetter: dict | None, termine: list[dict],
              geburtstage: list[str], jetzt: dt.datetime) -> str:
    s: list[str] = []
    wochentag = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag",
                 "Samstag", "Sonntag"][jetzt.weekday()]
    regen = wetter is not None and wetter["regen"] >= 50

    if figur == "vader":
        s.append(f"Guten Morgen. Ich habe dich erwartet. Heute ist {wochentag}.")
        if wetter:
            s.append(f"Das Wetter: {wetter['text']}, {grad(wetter['min'])} bis "
                     f"{grad(wetter['max'])} Grad.")
            if regen:
                s.append(f"Regen zu {wetter['regen']} Prozent. Nimm einen Schirm mit. "
                         "Ich dulde keine Ausreden.")
        if termine:
            s.append("Deine Befehle für heute:")
            s += [t_text(t, "Um {zeit}: {titel}.", "Den ganzen Tag: {titel}.") for t in termine]
        else:
            s.append("Heute hast du keine Termine. Nutze die Zeit weise.")
        for n in geburtstage:
            s.append(f"{n} hat heute Geburtstag. Vergiss es nicht. Das wäre ein Fehler.")
        s.append("Und jetzt geh. Die Macht ist mit dir.")
    elif figur == "trooper":
        s.append(f"Achtung. Guten Morgen. Lagebericht für {wochentag}.")
        if wetter:
            s.append(f"Wetterlage: {wetter['text']}. Temperatur {grad(wetter['min'])} bis "
                     f"{grad(wetter['max'])} Grad.")
            if regen:
                s.append("Regenschutz mitführen.")
        if termine:
            s.append(f"Einsatzplan: {len(termine)} {'Einsatz' if len(termine) == 1 else 'Einsätze'}.")
            s += [t_text(t, "Um {zeit}: {titel}.", "Ganztägig: {titel}.") for t in termine]
        else:
            s.append("Keine Einsätze heute. Bereitschaft halten.")
        if geburtstage:
            s.append(f"Geburtstag gemeldet: {aufzaehlung(geburtstage)}. Glückwünsche übermitteln.")
        s.append("Ende der Durchsage. Weitermachen.")
    elif figur == "yoda":
        s.append(f"Guten Morgen, hmm. {wochentag} heute es ist.")
        if wetter:
            s.append(f"Das Wetter, {wetter['text']} es wird. Zwischen {grad(wetter['min'])} "
                     f"und {grad(wetter['max'])} Grad es hat. Ja.")
            if regen:
                s.append("Einen Schirm mitnehmen du solltest, hmm.")
        if termine:
            s.append("Termine du hast, ja.")
            s += [t_text(t, "Um {zeit}, {titel} dich erwartet.",
                         "Den ganzen Tag, {titel} es ist.") for t in termine]
        else:
            s.append("Keine Termine heute du hast. Ausruhen du kannst, hmm.")
        for n in geburtstage:
            s.append(f"Geburtstag heute {n} hat. Gratulieren du musst.")
        s.append("Möge die Macht mit dir sein. Hmm, ja.")
    else:
        s.append(f"Guten Morgen. Heute ist {wochentag}.")
        if wetter:
            s.append(f"Das Wetter: {wetter['text']}, {grad(wetter['min'])} bis "
                     f"{grad(wetter['max'])} Grad.")
            if regen:
                s.append(f"Regenwahrscheinlichkeit {wetter['regen']} Prozent.")
        if termine:
            s += [t_text(t, "Um {zeit}: {titel}.", "Ganztägig: {titel}.") for t in termine]
        else:
            s.append("Heute stehen keine Termine an.")
        if geburtstage:
            s.append(f"Geburtstag hat heute {aufzaehlung(geburtstage)}.")
        s.append("Einen schönen Tag!")
    return " ".join(s)


def t_text(t: dict, mit_zeit: str, ganztags: str) -> str:
    vorlage = ganztags if t["ganztags"] else mit_zeit
    return vorlage.format(zeit=uhrzeit(t["beginn"]), titel=t["titel"])


# ---------------------------------------------------------------- Ton

RATE = "22050"
EFFEKTE = {
    # tiefer, langsamer, Maske (kurzes Echo), stark komprimiert, etwas Hall
    "vader": ["tempo", "0.9", "pitch", "-650", "bass", "+6", "lowpass", "3200",
              "echo", "0.8", "0.9", "7", "0.45",
              "compand", "0.02,0.2", "-60,-60,-30,-12,0,-4", "-3", "reverb", "20"],
    # Helm-Funk: schmales Band, verzerrt, hart komprimiert
    "trooper": ["sinc", "350-3000", "overdrive", "20",
                "compand", "0.005,0.1", "-60,-60,-25,-6,0,-3", "-2"],
    # hoeher, langsamer, kratzig, leicht zittrig
    "yoda": ["tempo", "0.9", "pitch", "350", "overdrive", "6", "tremolo", "6", "20",
             "treble", "+3"],
    "normal": [],
}


def sox(*args: str) -> None:
    subprocess.run(["sox", *args], check=True, capture_output=True)


def baue_ton(figur: str, text: str, stimme: str, ziel: Path) -> None:
    """Text -> Stimme (macOS 'say') -> Effekt (SoX) -> WAV 22 kHz mono."""
    if not shutil.which("sox"):
        raise RuntimeError("SoX fehlt: brew install sox")
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        roh = t / "roh.aiff"
        if shutil.which("say"):
            subprocess.run(["say", "-v", stimme, "-o", str(roh), text], check=True)
        elif shutil.which("espeak-ng"):  # nur zum Testen ohne Mac
            roh = t / "roh.wav"
            subprocess.run(["espeak-ng", "-v", "de", "-w", str(roh), text], check=True)
        else:
            raise RuntimeError("Keine Sprachausgabe gefunden (say)")
        stimme_wav = t / "stimme.wav"
        sox(str(roh), "-r", RATE, "-c", "1", "-b", "16", str(stimme_wav), *EFFEKTE[figur])

        teile = [stimme_wav]
        if figur == "vader":
            atem = t / "atem.wav"
            sox("-n", "-r", RATE, "-c", "1", "-b", "16", str(atem), "synth", "2.6",
                "brownnoise", "band", "900", "600", "tremolo", "0.77", "95",
                "fade", "q", "0.3", "2.6", "0.4", "vol", "0.6")
            teile = [atem, stimme_wav, atem]
        elif figur == "trooper":
            klick = t / "klick.wav"
            sox("-n", "-r", RATE, "-c", "1", "-b", "16", str(klick), "synth", "0.18",
                "whitenoise", "highpass", "1500", "fade", "0", "0.18", "0.1",
                "vol", "0.5", "pad", "0", "0.15")
            rauschen = t / "rauschen.wav"
            sox("-n", "-r", RATE, "-c", "1", "-b", "16", str(rauschen), "synth", "0.6",
                "pinknoise", "sinc", "400-3500", "fade", "0", "0.6", "0.5", "vol", "0.35")
            teile = [klick, stimme_wav, klick, rauschen]
        stille = t / "stille.wav"
        sox("-n", "-r", RATE, "-c", "1", "-b", "16", str(stille), "trim", "0", "0.3")
        teile = [stille, *teile, stille]
        zwischen = t / "ansage.wav"
        sox(*map(str, teile), str(zwischen), "gain", "-n", "-1")
        ziel.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(zwischen), ziel)


# ---------------------------------------------------------------- Ablauf

def figur_fuer(tag: dt.date, wunsch: str) -> str:
    if wunsch in FIGUREN:
        return wunsch
    return random.Random(tag.toordinal()).choice(("vader", "trooper", "yoda"))


def stimme_fuer(e: dict, figur: str) -> str:
    return e.get("stimme_pro_figur", {}).get(figur, e["stimme"])


def erstelle(e: dict, figur: str | None = None, jetzt: dt.datetime | None = None) -> dict:
    jetzt = jetzt or dt.datetime.now()
    figur = figur or figur_fuer(jetzt.date(), e["figur"])
    wetter = hole_wetter(e)
    termine, geburtstage = hole_kalender(jetzt.date(), e["kalender_ignorieren"])
    text = baue_text(figur, wetter, termine, geburtstage, jetzt)
    datei = DATEN / "ansage.wav"
    baue_ton(figur, text, stimme_fuer(e, figur), datei)
    info = {"figur": figur, "text": text, "gebaut": jetzt.isoformat(timespec="seconds"),
            "datei": str(datei)}
    print(f"Ansage gebaut ({figur}): {text}", flush=True)
    return info


def im_fenster(e: dict, jetzt: dt.datetime) -> bool:
    von = dt.time.fromisoformat(e["fenster_von"])
    bis = dt.time.fromisoformat(e["fenster_bis"])
    return von <= jetzt.time() <= bis


class Hub:
    def __init__(self, e: dict):
        self.e = e
        self.lock = threading.Lock()
        self.info: dict = {}
        self.gespielt_am: str = ""
        self.zustand = DATEN / "zustand.json"
        if self.zustand.exists():
            self.gespielt_am = json.loads(self.zustand.read_text()).get("gespielt_am", "")

    def speichern(self):
        DATEN.mkdir(parents=True, exist_ok=True)
        self.zustand.write_text(json.dumps({"gespielt_am": self.gespielt_am}))

    def neu(self):
        with self.lock:
            try:
                self.info = erstelle(self.e)
            except Exception as fehler:
                print(f"Fehler beim Bauen: {fehler}", flush=True)

    def schleife(self):
        """Baut die Ansage ab 1 Stunde vor dem Fenster regelmaessig neu."""
        while True:
            jetzt = dt.datetime.now()
            frueher = jetzt + dt.timedelta(hours=1)
            alt = (not self.info or dt.datetime.fromisoformat(self.info["gebaut"])
                   < jetzt - dt.timedelta(minutes=self.e["neu_bauen_minuten"])
                   or self.info["gebaut"][:10] != jetzt.date().isoformat())
            if (im_fenster(self.e, jetzt) or im_fenster(self.e, frueher)) and alt:
                self.neu()
            time.sleep(60)

    def bereit(self) -> bool:
        jetzt = dt.datetime.now()
        return (im_fenster(self.e, jetzt) and self.gespielt_am != jetzt.date().isoformat()
                and (DATEN / "ansage.wav").exists()
                and self.info.get("gebaut", "")[:10] == jetzt.date().isoformat())


def starte_server(e: dict) -> None:
    hub = Hub(e)
    threading.Thread(target=hub.schleife, daemon=True).start()

    class Anfrage(BaseHTTPRequestHandler):
        def antwort(self, code: int, inhalt: bytes, typ="text/plain; charset=utf-8"):
            self.send_response(code)
            self.send_header("Content-Type", typ)
            self.send_header("Content-Length", str(len(inhalt)))
            self.end_headers()
            self.wfile.write(inhalt)

        def do_GET(self):
            pfad = self.path.split("?")[0]
            if pfad == "/bereit":
                self.antwort(200, b"ja" if hub.bereit() else b"nein")
            elif pfad in ("/morgen.wav", "/ansage.wav"):
                datei = DATEN / "ansage.wav"
                if not datei.exists():
                    self.antwort(404, "Noch keine Ansage. /neu aufrufen.".encode())
                    return
                if pfad == "/morgen.wav":
                    hub.gespielt_am = dt.date.today().isoformat()
                    hub.speichern()
                    print("ESP32 spielt die Ansage ab.", flush=True)
                self.antwort(200, datei.read_bytes(), "audio/wav")
            elif pfad == "/neu":
                hub.neu()
                self.antwort(200, json.dumps(hub.info, ensure_ascii=False).encode())
            elif pfad == "/zuruecksetzen":
                hub.gespielt_am = ""
                hub.speichern()
                self.antwort(200, b"ok")
            elif pfad in ("/", "/status"):
                status = {**hub.info, "gespielt_am": hub.gespielt_am, "bereit": hub.bereit()}
                self.antwort(200, json.dumps(status, ensure_ascii=False, indent=1).encode(),
                             "application/json; charset=utf-8")
            else:
                self.antwort(404, b"unbekannt")

        def log_message(self, *_):
            pass

    print(f"Morgen-Ansage laeuft auf Port {e['port']}.", flush=True)
    ThreadingHTTPServer(("0.0.0.0", e["port"]), Anfrage).serve_forever()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--test", nargs="?", const="zufall", metavar="FIGUR",
                   help="Ansage bauen und abspielen (vader, trooper, yoda, normal)")
    p.add_argument("--text", action="store_true", help="nur die Texte zeigen")
    a = p.parse_args()
    e = lade_einstellungen()

    if a.text:
        heute = dt.datetime.now()
        wetter = hole_wetter(e)
        termine, geburtstage = hole_kalender(heute.date(), e["kalender_ignorieren"])
        for f in FIGUREN:
            print(f"--- {f}\n{baue_text(f, wetter, termine, geburtstage, heute)}\n")
        return
    if a.test:
        figur = None if a.test == "zufall" else a.test
        if figur and figur not in FIGUREN:
            sys.exit(f"Unbekannte Figur: {figur}. Moeglich: {', '.join(FIGUREN)}")
        info = erstelle(e, figur)
        if shutil.which("afplay"):
            subprocess.run(["afplay", info["datei"]])
        return
    starte_server(e)


if __name__ == "__main__":
    os.umask(0o022)
    main()
