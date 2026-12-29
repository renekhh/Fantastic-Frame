#!/usr/bin/env python3
"""
Fanbox - ein Programm fuer alles: LED-Ring, Kamera, Radar, Ereignisse, Push, Web-App.

    python3 app.py            # normaler Betrieb auf dem Pi
    python3 app.py --sim      # Simulation ohne Hardware (am PC testen)
Web-App: http://fanbox.local   (Port aus der Config, Standard 80, sonst 8080)
"""
import argparse
import json
import mimetypes
import os
import re
import shutil
import socket
import socketserver
import subprocess
import sys
import threading
import time
import http.server
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse, parse_qs

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import config as C          # noqa: E402
from led import fremde_ring_programme, LedService, EFFECTS          # noqa: E402
from camera import CameraService             # noqa: E402
from events import EventStore, ntfy_send, Radar   # noqa: E402
from radar_config import RadarConfig, RadarLive, GATE_M     # noqa: E402
import video as V                                # noqa: E402


class SimRadarConfig:
    """Stand-in for the serial radar settings in simulation mode."""
    error = None

    def __init__(self):
        self.v = {"reichweite_m": 4.5, "bewegung_m": 4.5, "still_m": 4.5, "nachlauf_s": 5,
                  "stufe_m": GATE_M, "schwelle_bewegung": [50, 50, 40, 30, 20, 15, 15, 15, 15],
                  "schwelle_still": [0, 0, 40, 40, 30, 30, 20, 20, 20]}

    def read(self):
        return dict(self.v)

    def write(self, reichweite_m, nachlauf_s):
        g = max(1, min(8, round(reichweite_m / GATE_M)))
        self.v.update(reichweite_m=round(g * GATE_M, 2), bewegung_m=round(g * GATE_M, 2),
                      still_m=round(g * GATE_M, 2), nachlauf_s=max(1, min(600, int(nachlauf_s))))
        return {"reichweite_m": self.v["reichweite_m"], "nachlauf_s": self.v["nachlauf_s"]}


class SimRadarLive:
    """Simulation: somebody walks slowly between 0.5 m and 5 m."""

    def get(self):
        import math
        t = time.time()
        pos = 2.75 + 2.25 * math.sin(t / 4)
        mv = [max(0, min(100, int(90 * math.exp(-((g + 0.5) * GATE_M - pos) ** 2 / 0.6)) + 3)) for g in range(9)]
        st = [max(0, min(100, int(30 * math.exp(-((g + 0.5) * GATE_M - 1.2) ** 2 / 0.4)) + 2)) for g in range(9)]
        return {"zustand": 3, "zustand_text": "Bewegung + ruhende Person",
                "bewegung_cm": int(pos * 100), "bewegung_staerke": max(mv),
                "still_cm": 120, "still_staerke": max(st), "abstand_cm": int(pos * 100),
                "stufen_bewegung": mv, "stufen_still": st}, None


VERSION = "0.1.0"
REPO = Path(__file__).resolve().parents[2]


def git(*args, timeout=20):
    r = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout + r.stderr).strip()


def git_version():
    code, out = git("log", "-1", "--format=%h|%cd", "--date=format:%d.%m.%Y %H:%M")
    if code != 0 or "|" not in out:
        return {"stand": None, "datum": None}
    h, d = out.split("|", 1)
    return {"stand": h, "datum": d}


def self_update():
    """git pull (like 'pi update'). Returns (ok, info dict)."""
    before = git_version()["stand"]
    code, out = git("pull", "--ff-only", timeout=120)
    if code != 0:
        return False, {"fehler": "Update fehlgeschlagen: " + out[-300:]}
    after = git_version()["stand"]
    changes = git("log", "--format=%s", f"{before}..{after}")[1].splitlines() if before != after else []
    return True, {"vorher": before, "nachher": after, "neu": before != after, "aenderungen": changes[:20]}


class Fanbox:
    def __init__(self, cfg, sim=False):
        self.cfg, self.sim = cfg, sim
        self.dir = C.data_dir(cfg)
        # gpiozero/lgpio writes small helper files into the CURRENT folder - under systemd
        # that is "/" (not writable) -> radar fails. Always work inside our data folder.
        os.chdir(self.dir)
        self.state = C.State(self.dir / "zustand.json")
        lc, kc = cfg["led"], cfg["kamera"]
        self.led = LedService(lc["anzahl"], lc["farbfolge"], sim=sim)
        saved = dict(self.state.data["led"])
        if saved.get("effekt") in ("kamin", "kerze", "glut"):   # fire effects are no longer offered
            saved["effekt"] = "farbe"
        self.led.set(**saved)
        try:
            self.led.set_recording(**self.state.data.get("aufnahme", {}))
        except (ValueError, TypeError):
            pass
        vc = cfg["video"]
        self.cam = CameraService(self.led, kc["breite"], kc["hoehe"], kc["fps"],
                                 kc["leerlauf_aus_sekunden"], sim=sim,
                                 history_s=vc.get("vorlauf_sekunden", 0) + 1)
        self.events = EventStore(self.dir / "ereignisse")
        for f in self.events.folder.glob(".clip_*"):      # left over after a power cut
            f.unlink(missing_ok=True)
        self.clip_active = False
        self.warm = False                   # camera kept running for the pre-roll
        self.radar = Radar(cfg["radar"]["gpio_out"], self.on_motion, sim=sim)
        self.radar_cfg = SimRadarConfig() if sim else RadarConfig(cfg["radar"].get("uart", "/dev/serial0"))
        self.radar_live = SimRadarLive() if sim else RadarLive(self.radar_cfg)
        self.started = time.time()
        self.software = git_version()
        self.last_motion_photo = 0.0
        self.listeners = []                 # live update queues (Server-Sent Events)
        self.lock = threading.Lock()

    # ------------------------------------------------------------------ lifecycle
    def start(self):
        self.led.start()
        self.set_armed(self.state.data["scharf"])
        threading.Thread(target=self._housekeeping, daemon=True).start()

    def stop(self):
        self.warm = False
        self.cam.close()
        self.led.stop()

    def health_line(self):
        """Temperature, free RAM, power warnings - written to the log every 10 min, so after
        a crash the log shows how the Pi was doing just before."""
        parts = []
        try:
            parts.append(f"{int(Path('/sys/class/thermal/thermal_zone0/temp').read_text()) / 1000:.0f} C")
        except (OSError, ValueError):
            pass
        try:
            mem = {l.split(":")[0]: int(l.split()[1]) for l in Path("/proc/meminfo").read_text().splitlines()[:5]}
            parts.append(f"RAM frei {mem.get('MemAvailable', 0) // 1024} MB")
        except (OSError, ValueError, IndexError):
            pass
        try:
            r = subprocess.run(["vcgencmd", "get_throttled"], capture_output=True, text=True, timeout=5)
            parts.append(r.stdout.strip())
        except (OSError, subprocess.SubprocessError):
            pass
        parts.append(f"Kamera {'an' if self.cam.running else 'aus'}, Video {'laeuft' if self.clip_active else '-'}")
        return "Zustand: " + ", ".join(parts)

    def _housekeeping(self):
        last_tl = 0.0
        last_clean = 0.0
        last_health = 0.0
        while True:
            now = time.time()
            if now - last_health > 600:
                last_health = now
                print(self.health_line())
            if now - last_clean > 300:
                if now - getattr(self, "_last_retention", 0) > 3600:
                    self.events.cleanup(self.cfg["speicherdauer_tage"])
                    self._last_retention = now
                pk = self.cfg.get("papierkorb", {})
                n = self.events.auto_empty_trash(pk.get("max_mb", 500), pk.get("min_frei_gb", 1.0))
                if n:
                    print(f"Papierkorb: {n} alte Fotos endgueltig geloescht (Speicher)")
                last_clean = now
            m = self.cfg.get("zeitraffer_minuten") or 0
            if m > 0 and now - last_tl >= m * 60:
                last_tl = now
                try:
                    jpg = self.cam.photo()
                    if jpg:
                        self.publish("ereignis", self.events.add("zeitraffer", jpg))
                except Exception as e:          # noqa: BLE001
                    print("Zeitraffer-Foto fehlgeschlagen:", e)
            time.sleep(5)

    # ------------------------------------------------------------------ live updates
    def publish(self, kind, data):
        msg = f"event: {kind}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n".encode()
        with self.lock:
            for q in list(self.listeners):
                q.append(msg)

    # ------------------------------------------------------------------ surveillance
    def video_on(self):
        return bool(self.cfg["video"].get("an")) and V.ffmpeg_available()

    def set_armed(self, on):
        """Switch the surveillance on/off. With a pre-roll the camera keeps running while
        armed, so a video also shows the seconds *before* the radar fired."""
        self.state.data["scharf"] = bool(on)
        need = bool(on) and self.video_on() and self.cfg["video"].get("vorlauf_sekunden", 0) > 0
        if need and not self.warm:
            try:
                self.cam.acquire()
                self.warm = True
            except Exception as e:              # noqa: BLE001
                print("Vorlauf: Kamera startet nicht:", e)
        elif not need and self.warm:
            self.warm = False
            self.cam.release()

    # ------------------------------------------------------------------ motion
    def on_motion(self):
        self.publish("radar", {"person": True})
        if not self.state.data["scharf"]:
            self.led.flash(1.0)
            return
        if self.clip_active:                    # the running video simply goes on
            return
        if time.time() - self.last_motion_photo < self.cfg["radar"]["pause_sekunden"]:
            return
        self.last_motion_photo = time.time()
        if self.video_on():
            self.clip_active = True
            threading.Thread(target=self._motion_clip, daemon=True).start()
        else:
            threading.Thread(target=self._motion_photo, daemon=True).start()

    def restart_later(self, delay=1.5):
        """End the program; systemd (Restart=always) starts it again within ~3 s."""
        def go():
            print("Neustart ueber die Web-App")
            try:
                self.stop()
            finally:
                os._exit(0)
        threading.Timer(delay, go).start()

    def _push(self, jpg, text):
        n = self.cfg["ntfy"]
        if n.get("kanal") and not self.sim:          # simulation never sends real pushes
            ok, txt = ntfy_send(n["server"], n["kanal"], f"{self.cfg['geraetename']}: Bewegung", text, jpg)
            if not ok:
                print("Push fehlgeschlagen:", txt)

    def _motion_photo(self):
        try:
            jpg = self.cam.photo()
        except Exception as e:                  # noqa: BLE001
            jpg = None
            print("Kamera-Fehler bei Bewegung:", e)
        ev = self.events.add("bewegung", jpg)
        self.publish("ereignis", ev)
        self._push(jpg, f"Bewegung erkannt um {datetime.now():%H:%M:%S}")

    def start_manual_video(self, seconds):
        """Video on button press - no radar, no push, also when the surveillance is off."""
        if self.clip_active:
            return False
        self.clip_active = True
        threading.Thread(target=self._motion_clip, args=(seconds,), daemon=True).start()
        return True

    def _motion_event(self, jpg, manual=False):
        """Create the event + push right away; the video is attached when it is finished."""
        ev = self.events.add("video" if manual else "bewegung", jpg, {"video": "laeuft"})
        self.publish("ereignis", ev)
        if manual:
            return ev
        threading.Thread(target=self._push, daemon=True,
                         args=(jpg, f"Bewegung erkannt um {datetime.now():%H:%M:%S} - Video folgt in der App")).start()
        return ev

    def _motion_clip(self, manual=0):
        """Record one video. manual = length in seconds for a button video, 0 = radar video."""
        vc = self.cfg["video"]
        fps = max(1, int(vc.get("fps", 10)))
        t0 = time.time()
        raw = self.events.folder / f".clip_{int(t0 * 1000)}.mjpg"
        ev, frames = None, 0
        first, best = V.BestFrame(), V.BestFrame()
        try:
            try:
                self.cam.acquire()
            except Exception as e:              # noqa: BLE001
                print("Kamera-Fehler bei Bewegung:", e)
                self.events.add("video" if manual else "bewegung", None)
                return
            w = V.ClipWriter(raw, fps)
            try:
                seq = self.cam.buffer.seq
                for t, f in self.cam.buffer.since(t0 - vc.get("vorlauf_sekunden", 0)):
                    w.add(t, f)                 # the seconds before the radar fired
                while True:
                    frame, seq = self.cam.buffer.next_frame(seq, 3)
                    now = time.time()
                    if frame:
                        w.add(now, frame)
                        best.offer(frame)
                        if now - t0 < 2.5:
                            first.offer(frame)
                    if ev is None and ((first.jpeg and now - t0 >= 2.0) or now - t0 >= 6):
                        ev = self._motion_event(first.jpeg, bool(manual))
                    if manual:
                        if now - t0 >= manual:
                            break
                        continue
                    gone = (not self.radar.present
                            and now - self.radar.last_change >= vc.get("nachlauf_sekunden", 3))
                    if (gone and now - t0 >= 3) or now - t0 >= vc.get("max_sekunden", 60):
                        break
            finally:
                w.close()
                frames = w.frames
                self.cam.release()
        finally:
            self.clip_active = False
        if ev is None:
            ev = self._motion_event(first.jpeg or best.jpeg, bool(manual))
        out = raw.with_suffix(".mp4")
        try:
            if frames < 2:
                raise RuntimeError("keine Bilder von der Kamera")
            secs = V.encode_mp4(raw, out, fps, vc.get("breite", 960))
            self.events.update(ev["id"], jpeg=best.jpeg, video_file=out,
                               video=True, dauer_s=round(frames / fps))
            print(f"Video {ev['id']}: {frames / fps:.0f} s, umgewandelt in {secs:.0f} s")
        except Exception as e:                  # noqa: BLE001
            print("Video fehlgeschlagen:", e)
            out.unlink(missing_ok=True)
            self.events.update(ev["id"], jpeg=best.jpeg, video=False)
        finally:
            raw.unlink(missing_ok=True)
        self.publish("ereignis", {"id": ev["id"], "typ": ev["typ"], "fertig": True})

    # ------------------------------------------------------------------ status
    def status(self):
        du = shutil.disk_usage(self.dir)
        temp = None
        try:
            temp = int(Path("/sys/class/thermal/thermal_zone0/temp").read_text()) / 1000
        except (OSError, ValueError):
            pass
        wifi = None
        try:
            for line in Path("/proc/net/wireless").read_text().splitlines()[2:]:
                wifi = int(float(line.split()[3]))      # signal level in dBm
        except (OSError, ValueError, IndexError):
            pass
        return {
            "geraet": self.cfg["geraetename"], "version": VERSION, "simulation": self.sim,
            "software": self.software,
            "scharf": self.state.data["scharf"],
            "video": self.video_on(), "video_laeuft": self.clip_active, "vorlauf_aktiv": self.warm,
            "aufnahme": self.cam.running, "zuschauer": self.cam.users,
            "kamera_fehler": self.cam.error,
            "radar": {"verfuegbar": self.radar.available or self.sim, "person": self.radar.present,
                      "fehler": self.radar.error},
            "led": dict(self.led.settings), "led_ring": self.led.hardware or self.sim,
            "led_fehler": self.led.error, "led_aufnahme_anzeige": self.led.rec_shown,
            "led_thread": self.led.thread.is_alive(),
            "led_fremd": [] if self.sim else fremde_ring_programme(),
            "push": bool(self.cfg["ntfy"].get("kanal")),
            "push_kanal": self.cfg["ntfy"].get("kanal", ""),
            "push_server": self.cfg["ntfy"].get("server", ""),
            "speicher_frei_gb": round(du.free / 1e9, 1),
            "temperatur_c": temp, "wlan_dbm": wifi,
            "laufzeit_min": int((time.time() - self.started) / 60),
            "zeitraffer_minuten": self.cfg.get("zeitraffer_minuten", 0),
            "speicherdauer_tage": self.cfg["speicherdauer_tage"],
            "papierkorb_anzahl": len(self.events.list_trash()),
            "papierkorb_mb": round(self.events.trash_bytes() / 1e6, 1),
        }

    def save_led(self):
        self.state.data["led"] = dict(self.led.settings)
        self.state.save()


# ====================================================================== web server
def make_handler(box):
    static = HERE / "static"

    class H(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        # ---------------------------------------------------------- helpers
        def _send(self, code, data, ctype="application/json; charset=utf-8", extra=None):
            if not isinstance(data, (bytes, bytearray)):
                data = json.dumps(data, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)

        def _body(self):
            n = int(self.headers.get("Content-Length") or 0)
            if not n:
                return {}
            try:
                return json.loads(self.rfile.read(n) or b"{}")
            except ValueError:
                return {}

        def _authorised(self):
            tok = box.cfg.get("token")
            if not tok:
                return True
            q = parse_qs(urlparse(self.path).query)
            return self.headers.get("X-Token") == tok or q.get("token", [""])[0] == tok

        # ---------------------------------------------------------- GET
        def do_GET(self):
            path = urlparse(self.path).path
            if path in ("/", "/index.html"):
                return self._file(static / "index.html")
            if path.startswith("/static/"):
                return self._file(static / Path(path).name)
            if path in ("/manifest.webmanifest", "/apple-touch-icon.png", "/favicon.ico"):
                name = {"/favicon.ico": "icon-192.png", "/apple-touch-icon.png": "icon-192.png"}.get(
                    path, path.lstrip("/"))
                return self._file(static / name)
            if not self._authorised():
                return self._send(401, {"fehler": "Token fehlt oder falsch"})
            if path == "/api/status":
                return self._send(200, box.status())
            if path == "/api/led":
                return self._send(200, {**box.led.settings, "effekte": EFFECTS, "aufnahme": dict(box.led.rec),
                                        "presets": box.state.data["presets"]})
            if path == "/api/radar/live":
                data, err = box.radar_live.get()
                return self._send(200, {"ok": data is not None, "daten": data, "person": box.radar.present,
                                        "fehler": err or (None if data else "warte auf Daten vom Radar …")})
            if path == "/api/radar":
                try:
                    return self._send(200, {"ok": True, **box.radar_cfg.read()})
                except Exception as e:      # noqa: BLE001
                    return self._send(200, {"ok": False, "fehler": str(e)})
            if path == "/api/trash":
                return self._send(200, box.events.list_trash())
            if path.startswith(("/api/events/", "/api/trash/")) and path.endswith(".mp4"):
                p = box.events.video_path(Path(path).stem, trash=path.startswith("/api/trash/"))
                return self._media(p) if p else self._send(404, {"fehler": "kein Video"})
            if path.startswith("/api/trash/") and path.endswith(".jpg"):
                p = box.events.trash_image_path(Path(path).stem)
                return self._file(p) if p else self._send(404, {"fehler": "kein Foto"})
            if path == "/api/events":
                return self._send(200, box.events.list())
            if path.startswith("/api/events/") and path.endswith(".jpg"):
                p = box.events.image_path(Path(path).stem)
                return self._file(p) if p else self._send(404, {"fehler": "kein Foto"})
            if path == "/api/snapshot":
                try:
                    jpg = box.cam.photo()
                except Exception as e:      # noqa: BLE001
                    return self._send(503, {"fehler": f"Kamera: {e}"})
                return self._send(200, jpg, "image/jpeg") if jpg else self._send(503, {"fehler": "kein Bild"})
            if path == "/api/live.jpg":
                try:
                    after = int(parse_qs(urlparse(self.path).query).get("nach", ["0"])[0])
                    jpg, seq = box.cam.live_frame(after)
                except Exception as e:      # noqa: BLE001
                    return self._send(503, {"fehler": f"Kamera: {e}"})
                if not jpg:
                    return self._send(503, {"fehler": "kein Bild"})
                return self._send(200, jpg, "image/jpeg", {"X-Bild": str(seq)})
            if path == "/stream.mjpg":
                return self._stream()
            if path == "/api/live":
                return self._sse()
            return self._send(404, {"fehler": "nicht gefunden"})

        do_HEAD = do_GET

        def _file(self, p):
            if not p or not Path(p).is_file():
                return self._send(404, {"fehler": "nicht gefunden"})
            ctype = mimetypes.guess_type(str(p))[0] or "application/octet-stream"
            if str(p).endswith(".webmanifest"):
                ctype = "application/manifest+json"
            return self._send(200, Path(p).read_bytes(), ctype)

        def _media(self, p):
            """Video with byte ranges - Safari/iPhone only plays videos served this way."""
            size = p.stat().st_size
            start, end = 0, size - 1
            m = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
            if m and (m.group(1) or m.group(2)):
                if m.group(1):
                    start = int(m.group(1))
                    end = min(int(m.group(2)), size - 1) if m.group(2) else size - 1
                else:                                   # "bytes=-500": the last 500 bytes
                    start = max(0, size - int(m.group(2)))
                if start > end:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                self.send_response(206)
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            else:
                self.send_response(200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(end - start + 1))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if self.command == "HEAD":
                return
            with open(p, "rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = f.read(min(65536, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)

        def _stream(self):
            try:
                box.cam.acquire()
            except Exception as e:           # noqa: BLE001
                print("Live: Kamera startet nicht:", e)
                return self._send(503, {"fehler": f"Kamera: {e}"})
            # a browser that vanished (WLAN weg, Laptop zugeklappt) must not keep the
            # camera and the red LED running: give up if a frame cannot be sent for 20 s
            self.connection.settimeout(20)
            grund, n, t0 = "Browser hat beendet", 0, time.time()
            print(f"Live: Start fuer {self.client_address[0]}")
            try:
                self.send_response(200)
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=FRAME")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Connection", "close")
                self.end_headers()
                seq = box.cam.buffer.seq
                while True:
                    frame, seq = box.cam.buffer.next_frame(seq, 10)
                    if frame is None:
                        grund = f"Kamera liefert seit 10 s kein Bild ({box.cam.error or 'kein Fehler gemeldet'})"
                        break
                    self.wfile.write(b"--FRAME\r\nContent-Type: image/jpeg\r\nContent-Length: "
                                     + str(len(frame)).encode() + b"\r\n\r\n" + frame + b"\r\n")
                    n += 1
            except (BrokenPipeError, ConnectionResetError):
                pass
            except (socket.timeout, TimeoutError):
                grund = "Browser nimmt 20 s nichts an (WLAN zu langsam oder weg)"
            except OSError as e:
                grund = f"Netzwerkfehler: {e}"
            finally:
                dauer = time.time() - t0
                print(f"Live: Ende nach {dauer:.0f} s, {n} Bilder ({n / max(dauer, 1):.1f}/s) - {grund}")
                box.cam.release()
                self.close_connection = True

        def _sse(self):
            q = []
            with box.lock:
                box.listeners.append(q)
            try:
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Connection", "close")
                self.end_headers()
                last_status = 0.0
                while True:
                    now = time.time()
                    if now - last_status > 2:
                        q.append(f"event: status\ndata: {json.dumps(box.status())}\n\n".encode())
                        last_status = now
                    q.append(f"event: ring\ndata: {json.dumps(box.led.preview())}\n\n".encode())
                    while q:
                        self.wfile.write(q.pop(0))
                    self.wfile.flush()
                    time.sleep(0.12)
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass
            finally:
                with box.lock:
                    if q in box.listeners:
                        box.listeners.remove(q)
                self.close_connection = True

        # ---------------------------------------------------------- POST
        def do_POST(self):
            path = urlparse(self.path).path
            if not self._authorised():
                return self._send(401, {"fehler": "Token fehlt oder falsch"})
            b = self._body()
            if path == "/api/led":
                try:
                    s = box.led.set(**{k: b.get(k) for k in ("effekt", "helligkeit", "tempo", "farbe")})
                except ValueError as e:
                    return self._send(400, {"fehler": str(e)})
                if b.get("speichern", True):
                    box.save_led()
                return self._send(200, s)
            if path == "/api/led/aufnahme":
                try:
                    r = box.led.set_recording(**{k: b.get(k) for k in ("farbe", "art", "tempo", "helligkeit")})
                except (ValueError, TypeError) as e:
                    return self._send(400, {"fehler": str(e)})
                box.state.data["aufnahme"] = r
                box.state.save()
                if b.get("vorschau"):
                    box.led.flash(4.0)          # show it on the ring for a moment
                return self._send(200, r)
            if path == "/api/led/presets":
                name = str(b.get("name", "")).strip()[:30]
                if not name:
                    return self._send(400, {"fehler": "Name fehlt"})
                if b.get("loeschen"):
                    box.state.data["presets"].pop(name, None)
                else:
                    box.state.data["presets"][name] = dict(box.led.settings)
                box.state.save()
                return self._send(200, box.state.data["presets"])
            if path in ("/api/arm", "/api/disarm"):
                box.set_armed(path == "/api/arm")
                box.state.save()
                box.publish("status", box.status())
                return self._send(200, {"scharf": box.state.data["scharf"]})
            if path == "/api/video":
                if not box.video_on():
                    return self._send(503, {"fehler": "Video nicht verfügbar (ffmpeg fehlt?)"})
                sek = max(3, min(int(b.get("sekunden", 10)), box.cfg["video"].get("max_sekunden", 60)))
                if not box.start_manual_video(sek):
                    return self._send(409, {"fehler": "Es läuft schon eine Videoaufnahme"})
                return self._send(200, {"ok": True, "sekunden": sek})
            if path == "/api/photo":
                try:
                    jpg = box.cam.photo()
                except Exception as e:      # noqa: BLE001
                    return self._send(503, {"fehler": f"Kamera: {e}"})
                if not jpg:
                    return self._send(503, {"fehler": "kein Bild von der Kamera"})
                ev = box.events.add("foto", jpg)
                box.publish("ereignis", ev)
                return self._send(200, ev)
            if path == "/api/events/delete":
                ok = box.events.delete(b.get("id", ""))
                return self._send(200 if ok else 404, {"ok": ok, "papierkorb": True})
            if path == "/api/radar":
                try:
                    r = box.radar_cfg.write(float(b.get("reichweite_m", 4.5)), int(b.get("nachlauf_s", 5)))
                    return self._send(200, {"ok": True, **r})
                except Exception as e:      # noqa: BLE001
                    return self._send(502, {"ok": False, "fehler": str(e)})
            if path == "/api/trash/restore":
                ok = box.events.restore(b.get("id", ""))
                return self._send(200 if ok else 404, {"ok": ok})
            if path == "/api/trash/empty":
                return self._send(200, {"geloescht": box.events.empty_trash()})
            if path == "/api/events/trigger":
                kind = b.get("type", "motion")
                if kind == "motion":
                    box.radar.simulate() if box.sim else box.on_motion()
                elif kind == "recording_start":
                    box.led.recording_begin()
                    threading.Timer(5, box.led.recording_end).start()
                return self._send(200, {"ok": True, "type": kind})
            if path == "/api/notify/test":
                n = box.cfg["ntfy"]
                if box.sim:
                    return self._send(200, {"ok": True, "info": "Simulation - nichts gesendet", "kanal": n.get("kanal")})
                try:
                    jpg = box.cam.photo()
                except Exception:               # noqa: BLE001
                    jpg = None
                ok, txt = ntfy_send(n["server"], n.get("kanal", ""), f"{box.cfg['geraetename']}: Test",
                                    "Test-Nachricht von deiner Fanbox", jpg)
                return self._send(200 if ok else 502, {"ok": ok, "info": txt, "kanal": n.get("kanal")})
            if path == "/api/config":
                changed = {}
                for k, conv in (("zeitraffer_minuten", float), ("speicherdauer_tage", float)):
                    if k in b:
                        box.cfg[k] = max(0.0, conv(b[k]))
                        changed[k] = box.cfg[k]
                if changed:
                    C.atomic_write_json(box.cfg["_pfad"], {k: v for k, v in box.cfg.items() if not k.startswith("_")})
                return self._send(200, changed)
            if path in ("/api/update", "/api/restart"):
                if box.sim:
                    return self._send(200, {"ok": True, "sim": True, "neu": False, "info": "Simulation - nichts geändert"})
                if not os.environ.get("INVOCATION_ID"):
                    return self._send(500, {"fehler": "Neustart geht nur, wenn die Fanbox als Dienst läuft "
                                            "(software/fanbox/install.sh)"})
                info = {"neu": True}
                if path == "/api/update":
                    try:
                        ok, info = self_update()
                    except Exception as e:  # noqa: BLE001
                        ok, info = False, {"fehler": f"Update fehlgeschlagen: {e}"}
                    if not ok:
                        return self._send(502, info)
                    print("Update ueber die Web-App:", info)
                if info["neu"]:
                    box.restart_later()
                return self._send(200, {"ok": True, **info})
            if path == "/api/shutdown":
                if b.get("bestaetigt") is not True:
                    return self._send(400, {"fehler": "Bitte bestaetigen"})
                if box.sim:
                    return self._send(200, {"ok": True, "sim": True})
                # check first that we may shut down (sudo without password), so the app can
                # show a real error instead of pretending; then power off 2 s later
                test = subprocess.run(["sudo", "-n", "-l", "/usr/sbin/shutdown"], capture_output=True, text=True)
                if test.returncode != 0:
                    print("Herunterfahren nicht erlaubt:", (test.stderr or test.stdout).strip())
                    return self._send(500, {"fehler": "Keine Berechtigung zum Herunterfahren – bitte "
                                            "software/fanbox/install.sh einmal neu ausfuehren"})
                print("Herunterfahren ueber die Web-App")
                subprocess.Popen(["sudo", "-n", "/usr/sbin/shutdown", "-h", "+0"],
                                 start_new_session=True)
                return self._send(200, {"ok": True})
            return self._send(404, {"fehler": "nicht gefunden"})

    return H


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    allow_reuse_address = True
    daemon_threads = True


class Server6(Server):
    address_family = socket.AF_INET6

    def server_bind(self):
        try:
            self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        except OSError:
            pass
        super().server_bind()


def make_server(port, handler):
    for cls, host in ((Server6, "::"), (Server, "")):
        try:
            return cls((host, port), handler)
        except OSError:
            continue
    raise OSError(f"Port {port} nicht verfuegbar")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Fanbox")
    ap.add_argument("--sim", action="store_true", help="Simulation ohne Hardware")
    ap.add_argument("--config", help="Pfad zur config.json")
    ap.add_argument("--port", type=int)
    a = ap.parse_args(argv)
    cfg = C.load_config(a.config)
    box = Fanbox(cfg, sim=a.sim)
    box.start()
    port = a.port or cfg["port"]
    try:
        srv = make_server(port, make_handler(box))
    except OSError:
        port = 8080
        srv = make_server(port, make_handler(box))
    host = socket.gethostname()
    print(f"Fanbox {VERSION} laeuft:  http://{host}.local{'' if port == 80 else f':{port}'}")
    print(f"Konfiguration: {cfg['_pfad']}   Daten: {box.dir}")
    for p in ([] if a.sim else fremde_ring_programme()):
        print("ACHTUNG: anderes Programm steuert den LED-Ring mit:", p)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nBeendet.")
    finally:
        box.stop()
        srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
