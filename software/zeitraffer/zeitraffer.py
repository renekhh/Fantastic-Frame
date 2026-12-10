#!/usr/bin/env python3
"""
Zeitraffer: alle X Minuten ein Foto, Ansicht im Browser.

    python3 zeitraffer.py                  # alle 5 Minuten, Fotos 7 Tage aufheben
    python3 zeitraffer.py --minuten 10     # alle 10 Minuten
    python3 zeitraffer.py --tage 3         # nur 3 Tage aufheben
Ansehen: im Browser http://fanbox.local:8000
Beenden: Strg+C

While a photo is taken the LED ring glows red (recording indicator; it cannot be
switched off, only dimmed with --led-helligkeit). The LED ring is shared with the
Kaminfeuer program - stop its autostart first: sudo systemctl stop kaminfeuer
"""
import argparse
import html
import http.server
import shutil
import socket
import subprocess
import sys
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "kaminfeuer"))


# ----------------------------------------------------------------------------- LED
class RecordingLed:
    """Red ring while recording. Falls back to 'no LED' only if the ring is missing."""

    def __init__(self, brightness, leds=16):
        self.ring = None
        self.n = leds
        b = max(0.15, min(1.0, brightness))          # never fully dark while recording
        try:
            import kaminfeuer as k
            self.ring = k.SpiRing(leds)
            self.on_px = [(k.to_led(1.0, b), k.to_led(0.02, b), 0)] * leds
        except Exception as e:                          # noqa: BLE001
            print(f"Hinweis: LED-Ring nicht erreichbar ({e}). Fuer Tests ok - im Rahmen ist die "
                  "Aufnahme-Anzeige Pflicht!")

    def __enter__(self):
        if self.ring:
            self.ring.show(self.on_px)
        return self

    def __exit__(self, *exc):
        if self.ring:
            self.ring.show([(0, 0, 0)] * self.n)


# ----------------------------------------------------------------------------- camera
def camera_cmd():
    for p in ("rpicam-still", "libcamera-still"):
        if shutil.which(p):
            return p
    sys.exit("Kamera-Programme fehlen. Erst den Kameratest ausfuehren "
             "(installiert sie): bash fantastic-frame/software/kameratest/kameratest.sh")


def take_photo(cmd, path, width, height):
    base = [cmd, "-n", "-t", "1500", "--width", str(width), "--height", str(height), "-o", str(path)]
    for extra in (["--autofocus-on-capture"], []):
        r = subprocess.run(base[:1] + extra + base[1:], capture_output=True, text=True)
        if r.returncode == 0 and path.exists():
            return True
    print("Foto fehlgeschlagen:", (r.stderr or "").strip().splitlines()[-1:] )
    return False


# ----------------------------------------------------------------------------- storage
def cleanup(folder, days, now=None):
    """Delete photos older than `days`. Returns number of deleted files."""
    now = now or datetime.now()
    limit = now - timedelta(days=days)
    n = 0
    for f in folder.glob("foto_*.jpg"):
        try:
            ts = datetime.strptime(f.stem[5:], "%Y%m%d_%H%M%S")
        except ValueError:
            continue
        if ts < limit:
            f.unlink()
            n += 1
    return n


def label(p):
    """foto_20261210_183000.jpg -> '10.12. 18:30'"""
    d, t = p.stem[5:13], p.stem[14:20]
    return f"{d[6:8]}.{d[4:6]}. {t[0:2]}:{t[2:4]}"


def photos(folder):
    return sorted(folder.glob("foto_*.jpg"), reverse=True)


# ----------------------------------------------------------------------------- web view
def make_handler(folder, interval_min):
    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(folder), **kw)

        def log_message(self, *a):
            pass

        def do_GET(self):
            if self.path not in ("/", "/index.html"):
                return super().do_GET()
            items = photos(folder)
            newest = items[0].name if items else None
            rows = "".join(
                f'<a href="{html.escape(p.name)}"><img loading="lazy" src="{html.escape(p.name)}">'
                f'<span>{label(p)}</span></a>'
                for p in items[:96])
            body = f"""<!doctype html><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<meta http-equiv=refresh content="{max(60, int(interval_min * 60))}">
<title>Fanbox Zeitraffer</title>
<style>body{{font-family:sans-serif;background:#111;color:#eee;margin:16px}}
.big{{max-width:100%;border-radius:8px}}.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:8px}}
.grid img{{width:100%;border-radius:4px}}.grid a{{color:#aaa;text-decoration:none;font-size:12px}}</style>
<h2>Fanbox Zeitraffer</h2><p>Foto alle {interval_min:g} Minuten · {len(items)} Fotos gespeichert</p>
{f'<p><b>Neuestes Foto:</b> {html.escape(newest)}</p><a href="{html.escape(newest)}"><img class=big src="{html.escape(newest)}"></a>' if newest else '<p>Noch kein Foto.</p>'}
<h3>Letzte Fotos</h3><div class=grid>{rows}</div>"""
            data = body.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
    return Handler


# ----------------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description="Zeitraffer: alle X Minuten ein Foto")
    ap.add_argument("--minuten", type=float, default=5.0)
    ap.add_argument("--tage", type=float, default=7.0, help="Fotos so viele Tage aufheben")
    ap.add_argument("--ordner", default=str(Path.home() / "zeitraffer"))
    ap.add_argument("--breite", type=int, default=2304)
    ap.add_argument("--hoehe", type=int, default=1296)
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--led-helligkeit", type=float, default=0.3,
                    help="Helligkeit der Aufnahme-Anzeige (min. 0.15, nicht abschaltbar)")
    a = ap.parse_args(argv)

    folder = Path(a.ordner)
    folder.mkdir(parents=True, exist_ok=True)
    cmd = camera_cmd()
    led = RecordingLed(a.led_helligkeit)

    class DualStack(http.server.ThreadingHTTPServer):
        address_family = socket.AF_INET6

        def server_bind(self):
            try:
                self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
            except OSError:
                pass
            super().server_bind()

    try:
        srv = DualStack(("::", a.port), make_handler(folder, a.minuten))
    except OSError:                      # no IPv6 on this machine -> IPv4 only
        srv = http.server.ThreadingHTTPServer(("", a.port), make_handler(folder, a.minuten))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"Zeitraffer laeuft: alle {a.minuten:g} Minuten ein Foto -> {folder}")
    print(f"Ansehen im Browser: http://fanbox.local:{a.port}   (Beenden mit Strg+C)")

    try:
        while True:
            t0 = time.monotonic()
            f = folder / f"foto_{datetime.now():%Y%m%d_%H%M%S}.jpg"
            with led:
                ok = take_photo(cmd, f, a.breite, a.hoehe)
            if ok:
                print(f"{datetime.now():%H:%M:%S}  Foto gespeichert: {f.name}")
            removed = cleanup(folder, a.tage)
            if removed:
                print(f"           {removed} alte Fotos geloescht")
            time.sleep(max(1.0, a.minuten * 60 - (time.monotonic() - t0)))
    except KeyboardInterrupt:
        print("\nBeendet.")
    finally:
        srv.shutdown()
        led.__exit__()
    return 0


if __name__ == "__main__":
    sys.exit(main())
