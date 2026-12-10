#!/usr/bin/env python3
"""
Radartest fuer den HLK-LD2410C am Raspberry Pi.

    python3 radartest.py               # zeigt "Person erkannt / frei" (Pin OUT)
    python3 radartest.py --entfernung  # zusaetzlich Entfernung + Signalstaerke (serielle Leitung)
Beenden mit Strg+C.

Anschluss (Strom AUS beim Verkabeln!):
    Radar VCC -> Pin 4  (5V)        Radar OUT -> Pin 11 (GPIO17)
    Radar GND -> Pin 9  (GND)       Radar TX  -> Pin 10 (RXD)   (nur fuer --entfernung)
                                    Radar RX  -> Pin 8  (TXD)   (nur fuer --entfernung)
"""
import argparse
import sys
import threading
import time
from datetime import datetime

OUT_GPIO = 17
STATE = {0: "niemand", 1: "Bewegung", 2: "Person still", 3: "Bewegung + Person still"}


# ----------------------------------------------------------------------------- UART protocol
HEAD, TAIL = b"\xF4\xF3\xF2\xF1", b"\xF8\xF7\xF6\xF5"


def parse_frames(buf):
    """Extract LD2410 report frames from a byte buffer.
    Returns (list of dicts, remaining buffer)."""
    out = []
    while True:
        i = buf.find(HEAD)
        if i < 0:
            return out, buf[-3:]
        if len(buf) < i + 6:
            return out, buf[i:]
        n = int.from_bytes(buf[i + 4:i + 6], "little")
        end = i + 6 + n + 4
        if len(buf) < end:
            return out, buf[i:]
        data, tail = buf[i + 6:i + 6 + n], buf[i + 6 + n:end]
        buf = buf[end:]
        if tail != TAIL or len(data) < 13 or data[1] != 0xAA:
            continue
        out.append({
            "zustand": data[2],
            "bewegung_cm": int.from_bytes(data[3:5], "little"),
            "bewegung_energie": data[5],
            "still_cm": int.from_bytes(data[6:8], "little"),
            "still_energie": data[8],
            "abstand_cm": int.from_bytes(data[9:11], "little"),
        })


def uart_reader(latest, stop):
    import serial  # apt: python3-serial
    with serial.Serial("/dev/serial0", 256000, timeout=0.2) as s:
        buf = b""
        while not stop.is_set():
            buf += s.read(256)
            frames, buf = parse_frames(buf)
            if frames:
                latest["frame"] = frames[-1]
                latest["zeit"] = time.monotonic()


# ----------------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description="Radartest HLK-LD2410C")
    ap.add_argument("--entfernung", action="store_true",
                    help="Entfernung ueber die serielle Leitung lesen (TX/RX angeschlossen)")
    a = ap.parse_args(argv)

    try:
        from gpiozero import DigitalInputDevice
    except ImportError:
        sys.exit("gpiozero fehlt:  sudo apt-get install -y python3-gpiozero")
    out = DigitalInputDevice(OUT_GPIO, pull_up=False)

    latest, stop = {}, threading.Event()
    if a.entfernung:
        try:
            import serial  # noqa: F401
        except ImportError:
            sys.exit("Fuer --entfernung erst einmalig:  bash fantastic-frame/software/radartest/install.sh")
        threading.Thread(target=uart_reader, args=(latest, stop), daemon=True).start()

    print("Radartest laeuft - beweg dich vor dem Sensor, setz dich still hin, geh weg.")
    print("Beenden mit Strg+C.\n")
    last, count, t_change = None, 0, time.monotonic()
    try:
        while True:
            now = out.value
            if now != last:
                if now:
                    count += 1
                ts = datetime.now().strftime("%H:%M:%S")
                txt = "\x1b[1;31mPERSON ERKANNT\x1b[0m" if now else "\x1b[32mfrei\x1b[0m"
                dur = f"(vorher {time.monotonic() - t_change:4.0f} s)" if last is not None else ""
                print(f"{ts}  {txt}   Ereignisse: {count} {dur}")
                last, t_change = now, time.monotonic()
            if a.entfernung:
                f = latest.get("frame")
                if f and time.monotonic() - latest.get("zeit", 0) < 2:
                    sys.stdout.write(
                        f"\r   {STATE.get(f['zustand'], '?'):24s} Abstand {f['abstand_cm']:4d} cm  "
                        f"(Bewegung {f['bewegung_cm']:4d} cm / {f['bewegung_energie']:3d}%,"
                        f" still {f['still_cm']:4d} cm / {f['still_energie']:3d}%)   ")
                    sys.stdout.flush()
                elif not latest:
                    sys.stdout.write("\r   (warte auf Daten von der seriellen Leitung ...)   ")
                    sys.stdout.flush()
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("\nBeendet.")
    finally:
        stop.set()
    return 0


if __name__ == "__main__":
    sys.exit(main())
