"""Event store (photos + JSON lines), retention, push via ntfy, radar input."""
import json
import threading
import time
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path


class EventStore:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.index = self.folder / "ereignisse.jsonl"
        self.lock = threading.Lock()

    def add(self, kind, jpeg=None, info=None):
        now = datetime.now()
        eid = now.strftime("%Y%m%d_%H%M%S_%f")[:-3]
        ev = {"id": eid, "typ": kind, "zeit": now.isoformat(timespec="seconds"),
              "foto": bool(jpeg), **(info or {})}
        with self.lock:
            if jpeg:
                tmp = self.folder / f"{eid}.jpg.tmp"
                tmp.write_bytes(jpeg)
                tmp.replace(self.folder / f"{eid}.jpg")
            with open(self.index, "a", encoding="utf-8") as f:
                f.write(json.dumps(ev, ensure_ascii=False) + "\n")
        return ev

    def list(self, limit=100):
        if not self.index.exists():
            return []
        lines = self.index.read_text(encoding="utf-8").splitlines()
        out = []
        for line in reversed(lines):
            try:
                ev = json.loads(line)
            except ValueError:            # half-written line after a power cut
                continue
            if ev.get("foto") and not (self.folder / f"{ev['id']}.jpg").exists():
                ev["foto"] = False
            out.append(ev)
            if len(out) >= limit:
                break
        return out

    def delete(self, eid):
        """Remove one event (photo + index line). Returns True if something was deleted."""
        eid = Path(str(eid)).name
        found = False
        with self.lock:
            img = self.folder / f"{eid}.jpg"
            if img.exists():
                img.unlink()
                found = True
            if self.index.exists():
                keep = []
                for line in self.index.read_text(encoding="utf-8").splitlines():
                    try:
                        if json.loads(line).get("id") == eid:
                            found = True
                            continue
                    except ValueError:
                        continue
                    keep.append(line)
                tmp = self.index.with_suffix(".tmp")
                tmp.write_text("".join(x + "\n" for x in keep), encoding="utf-8")
                tmp.replace(self.index)
        return found

    def image_path(self, eid):
        p = self.folder / f"{Path(eid).name}.jpg"
        return p if p.exists() else None

    def cleanup(self, days, now=None):
        limit = (now or datetime.now()) - timedelta(days=days)
        removed = 0
        with self.lock:
            for f in self.folder.glob("*.jpg"):
                try:
                    ts = datetime.strptime(f.stem[:15], "%Y%m%d_%H%M%S")
                except ValueError:
                    continue
                if ts < limit:
                    f.unlink()
                    removed += 1
            if self.index.exists():
                keep = []
                for line in self.index.read_text(encoding="utf-8").splitlines():
                    try:
                        if datetime.fromisoformat(json.loads(line)["zeit"]) >= limit:
                            keep.append(line)
                    except (ValueError, KeyError):
                        pass
                tmp = self.index.with_suffix(".tmp")
                tmp.write_text("".join(x + "\n" for x in keep), encoding="utf-8")
                tmp.replace(self.index)
        return removed


def ntfy_send(server, channel, title, message, jpeg=None, timeout=15):
    """Push to the ntfy app. Returns (ok, text)."""
    if not channel:
        return False, "kein ntfy-Kanal eingetragen"
    url = f"{server.rstrip('/')}/{channel}"
    headers = {"Title": title.encode("utf-8").decode("latin-1", "ignore"), "Tags": "camera"}
    if jpeg:
        headers.update({"Filename": "fanbox.jpg", "Message": message.encode("utf-8").decode("latin-1", "ignore")})
        req = urllib.request.Request(url, data=jpeg, headers=headers, method="PUT")
    else:
        req = urllib.request.Request(url, data=message.encode("utf-8"), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return 200 <= r.status < 300, f"HTTP {r.status}"
    except Exception as e:                    # noqa: BLE001
        return False, str(e)


class Radar:
    """HLK-LD2410C OUT pin -> callback on 'person detected'."""

    def __init__(self, gpio, on_detect, sim=False):
        self.on_detect = on_detect
        self.present = False
        self.last_change = time.time()
        self.available = False
        self.error = None
        self.dev = None
        if sim:
            return
        try:
            from gpiozero import DigitalInputDevice
            self.dev = DigitalInputDevice(gpio, pull_up=False)
            self.dev.when_activated = self._on
            self.dev.when_deactivated = self._off
            self.present = bool(self.dev.value)
            self.available = True
        except Exception as e:                # noqa: BLE001
            self.error = f"{type(e).__name__}: {e}"
            print(f"Radar nicht verfuegbar ({self.error}) - laufe ohne Radar weiter.")

    def _on(self):
        self.present, self.last_change = True, time.time()
        self.on_detect()

    def _off(self):
        self.present, self.last_change = False, time.time()

    def simulate(self):
        self._on()
        threading.Timer(5, self._off).start()
