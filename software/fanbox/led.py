"""LED ring service: one render loop owns the ring. Effects + recording indicator."""
import math
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "kaminfeuer"))
import kaminfeuer as kf  # noqa: E402  (re-use fire effect + SPI driver)

# Recording indicator: dimmable but NEVER below this brightness and not switchable off
# (legal requirement, § 8 TDDDG). Fixed in code on purpose - not in config/API.
MIN_REC_BRIGHTNESS = 0.15

EFFECTS = ["kamin", "kerze", "glut", "farbe", "atmen", "aus"]


def hex_to_rgb(h):
    h = h.lstrip("#")
    if len(h) != 6:
        return (1.0, 0.4, 0.0)
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    # colour picker values are "screen" values -> linear light for the LEDs
    return tuple(c ** kf.GAMMA for c in (r, g, b))


def puls_sekunden(tempo):
    """Tempo 0..1 -> seconds per pulse: 0 = 10 s (very slow), 1 = 0.6 s (fast)."""
    t = max(0.0, min(1.0, float(tempo)))
    return 10.0 * (0.6 / 10.0) ** t


class NullRing:
    def __init__(self, n, order="GRB"):
        self.n = n

    def show(self, pixels):
        pass

    def close(self):
        pass


class LedService:
    def __init__(self, count=16, order="GRB", sim=False, fps=40):
        self.n = count
        self.fps = fps
        try:
            self.ring = NullRing(count) if sim else kf.SpiRing(count, order)
            self.hardware = not sim
        except Exception as e:   # noqa: BLE001 - ring missing / SPI off
            print(f"LED-Ring nicht erreichbar ({e}) - laufe ohne Ring weiter.")
            self.ring, self.hardware = NullRing(count), False
        self.lock = threading.Lock()
        self.settings = {"effekt": "farbe", "helligkeit": 0.5, "tempo": 0.5, "farbe": "#ff6a00"}
        self._phase = 0.0              # pulse phase (accumulated, so speed changes do not jump)
        self._bright = 0.0              # smoothed brightness
        self._fires = {}
        self.recording = 0              # >0 = camera running -> indicator
        # recording indicator: colour/pulse adjustable, but never off and never darker than
        # MIN_REC_BRIGHTNESS (see top of file)
        self.rec = {"farbe": "#ff0000", "art": "puls", "tempo": 0.5, "helligkeit": 0.35}
        self._rec_phase = 0.0
        self.flash_until = 0.0          # short motion flash (radar) without camera
        self.frame = [(0.0, 0.0, 0.0)] * count   # last frame, linear 0..1 (for UI preview)
        self._stop = threading.Event()
        self.error = None
        self.rec_shown = False
        self._t0 = time.monotonic()
        self.thread = threading.Thread(target=self._loop, daemon=True)

    # ------------------------------------------------------------------ API
    def start(self):
        self.thread.start()

    def stop(self):
        self._stop.set()
        self.thread.join(timeout=2)
        self.ring.show([(0, 0, 0)] * self.n)
        self.ring.close()

    def set(self, **kw):
        with self.lock:
            for k in ("effekt", "helligkeit", "tempo", "farbe"):
                if k in kw and kw[k] is not None:
                    v = kw[k]
                    if k == "effekt" and v in ("kamin", "kerze", "glut"):
                        v = "farbe"         # fire effects are no longer offered (old presets)
                    if k == "effekt" and v not in EFFECTS:
                        raise ValueError(f"unbekannter Effekt: {v}")
                    if k in ("helligkeit", "tempo"):
                        v = max(0.0, min(1.0, float(v)))
                    self.settings[k] = v
            return dict(self.settings)

    def set_recording(self, **kw):
        with self.lock:
            if kw.get("farbe"):
                h = str(kw["farbe"]).strip()
                if len(h.lstrip("#")) != 6:
                    raise ValueError("Farbe bitte als #rrggbb")
                self.rec["farbe"] = "#" + h.lstrip("#").lower()
            if kw.get("art") is not None:
                if kw["art"] not in ("fest", "puls"):
                    raise ValueError("Art: fest oder puls")
                self.rec["art"] = kw["art"]
            if kw.get("tempo") is not None:
                self.rec["tempo"] = max(0.0, min(1.0, float(kw["tempo"])))
            if kw.get("helligkeit") is not None:
                self.rec["helligkeit"] = max(MIN_REC_BRIGHTNESS, min(1.0, float(kw["helligkeit"])))
            return dict(self.rec)

    def recording_begin(self):
        with self.lock:
            self.recording += 1

    def recording_end(self):
        with self.lock:
            self.recording = max(0, self.recording - 1)

    def flash(self, seconds=1.5):
        self.flash_until = time.monotonic() + seconds

    def preview(self):
        """Current frame as screen colours '#rrggbb' for the web app."""
        return ["#%02x%02x%02x" % tuple(kf.to_screen(c) for c in px) for px in self.frame]

    # ------------------------------------------------------------------ render
    def _effect_frame(self, s, dt, t):
        e = s["effekt"]
        if e in ("kamin", "kerze", "glut"):
            f = self._fires.get(e)
            if f is None:
                f = self._fires[e] = kf.Fire(self.n, e)
            f.tempo = max(0.1, s["tempo"] * 1.2)
            return f.step(dt)
        if e == "farbe":
            return [hex_to_rgb(s["farbe"])] * self.n
        if e == "atmen":
            r, g, b = hex_to_rgb(s["farbe"])
            self._phase += dt * 2 * math.pi / puls_sekunden(s["tempo"])
            k = 0.08 + 0.92 * (0.5 - 0.5 * math.cos(self._phase))
            return [(r * k, g * k, b * k)] * self.n
        return [(0.0, 0.0, 0.0)] * self.n

    def _recording_frame(self, dt):
        r = self.rec
        col = hex_to_rgb(r["farbe"])
        m = max(col)
        # any colour must stay clearly visible: scale it to full strength, black -> red
        col = tuple(c / m for c in col) if m > 0.001 else (1.0, 0.0, 0.0)
        b = max(MIN_REC_BRIGHTNESS, r["helligkeit"]) ** kf.GAMMA
        if r["art"] == "puls":
            self._rec_phase += dt * 2 * math.pi / puls_sekunden(r["tempo"])
            k = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(self._rec_phase))   # never goes dark
        else:
            k = 1.0
        return [tuple(c * b * k for c in col)] * self.n

    def _loop(self):
        dt = 1.0 / self.fps
        nxt = time.monotonic()
        while not self._stop.is_set():
            try:
                self._render(dt)
                self.error = None
            except Exception as e:      # noqa: BLE001 - never let the ring freeze silently
                if str(e) != self.error:
                    print("LED-Ring Fehler:", e)
                self.error = str(e)
                time.sleep(0.5)
            nxt += dt
            time.sleep(max(0.0, nxt - time.monotonic()))

    def _render(self, dt):
        if True:
            t = time.monotonic() - self._t0
            with self.lock:
                s = dict(self.settings)
                rec = self.recording > 0 or time.monotonic() < self.flash_until
            target = s["helligkeit"] if s["effekt"] != "aus" else 0.0
            self._bright += (target - self._bright) * min(1.0, dt * 8)     # soft changes
            if rec:
                frame = self._recording_frame(dt)
            else:
                lin = self._bright ** kf.GAMMA
                frame = [tuple(c * lin for c in px) for px in self._effect_frame(s, dt, t)]
            self.frame = frame
            self.ring.show([tuple(int(round(max(0.0, min(1.0, c)) * 255)) for c in px)
                            for px in frame])
            self.rec_shown = rec


def fremde_ring_programme():
    """Other programs that also drive the LED ring (e.g. the old kaminfeuer.py)."""
    import os
    found = []
    for pid in os.listdir("/proc"):
        if not pid.isdigit() or int(pid) == os.getpid():
            continue
        try:
            cmd = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace")
        except OSError:
            continue
        if "kaminfeuer.py" in cmd:
            found.append(f"{pid}: {cmd.strip()[:80]}")
    return found
