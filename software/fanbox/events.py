"""Event store (photo + optional video per event, JSON lines), retention, push via ntfy, radar input."""
import json
import shutil
import threading
import time
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path


MEDIA = (".jpg", ".mp4")          # files that belong to one event: <id>.jpg, <id>.mp4


class EventStore:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.index = self.folder / "ereignisse.jsonl"
        self.trash = self.folder / "papierkorb"
        self.trash_index = self.trash / "papierkorb.jsonl"
        self.trash.mkdir(exist_ok=True)
        self.lock = threading.RLock()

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
            if ev.get("video") is True and not (self.folder / f"{ev['id']}.mp4").exists():
                ev["video"] = False
            out.append(ev)
            if len(out) >= limit:
                break
        return out

    # ---------------------------------------------------------------- trash (Papierkorb)
    def _rewrite(self, path, lines):
        tmp = path.with_suffix(".tmp")
        tmp.write_text("".join(x + "\n" for x in lines), encoding="utf-8")
        tmp.replace(path)

    def _take(self, index, eid):
        """Remove the entry `eid` from an index file and return it (or None)."""
        if not index.exists():
            return None
        keep, hit = [], None
        for line in index.read_text(encoding="utf-8").splitlines():
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if ev.get("id") == eid and hit is None:
                hit = ev
            else:
                keep.append(line)
        self._rewrite(index, keep)
        return hit

    def _patch(self, index, eid, fields):
        """Change fields of entry `eid` inside an index file. True if found."""
        if not index.exists():
            return False
        lines, hit = [], False
        for line in index.read_text(encoding="utf-8").splitlines():
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if ev.get("id") == eid:
                ev.update(fields)
                hit = True
            lines.append(json.dumps(ev, ensure_ascii=False))
        if hit:
            self._rewrite(index, lines)
        return hit

    def update(self, eid, jpeg=None, video_file=None, **fields):
        """Change an event later (new preview photo, finished video, ...). It may already be
        in the trash - then the files go there. False if the event is gone completely."""
        eid = Path(str(eid)).name
        with self.lock:
            for folder, index in ((self.folder, self.index), (self.trash, self.trash_index)):
                if self._patch(index, eid, fields):
                    if jpeg:
                        tmp = folder / f"{eid}.jpg.tmp"
                        tmp.write_bytes(jpeg)
                        tmp.replace(folder / f"{eid}.jpg")
                    if video_file:
                        Path(video_file).replace(folder / f"{eid}.mp4")
                    return True
        if video_file:
            Path(video_file).unlink(missing_ok=True)
        return False

    def delete(self, eid):
        """Move one event (photo + entry) into the trash. True if found."""
        eid = Path(str(eid)).name
        with self.lock:
            ev = self._take(self.index, eid)
            img = self.folder / f"{eid}.jpg"
            if ev is None and not img.exists():
                return False
            ev = ev or {"id": eid, "typ": "foto", "zeit": datetime.now().isoformat(timespec="seconds")}
            ev["geloescht"] = datetime.now().isoformat(timespec="seconds")
            self.trash.mkdir(exist_ok=True)
            for ext in MEDIA:
                f = self.folder / f"{eid}{ext}"
                if f.exists():
                    f.replace(self.trash / f.name)
            with open(self.trash_index, "a", encoding="utf-8") as f:
                f.write(json.dumps(ev, ensure_ascii=False) + "\n")
        return True

    def restore(self, eid):
        eid = Path(str(eid)).name
        with self.lock:
            ev = self._take(self.trash_index, eid)
            if ev is None:
                return False
            ev.pop("geloescht", None)
            for ext in MEDIA:
                f = self.trash / f"{eid}{ext}"
                if f.exists():
                    f.replace(self.folder / f.name)
            with open(self.index, "a", encoding="utf-8") as f:
                f.write(json.dumps(ev, ensure_ascii=False) + "\n")
        return True

    def list_trash(self):
        if not self.trash_index.exists():
            return []
        out = []
        for line in reversed(self.trash_index.read_text(encoding="utf-8").splitlines()):
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
        return out

    def trash_bytes(self):
        if not self.trash.exists():
            return 0
        return sum(f.stat().st_size for ext in MEDIA for f in self.trash.glob(f"*{ext}"))

    def empty_trash(self, keep_newest=0):
        """Delete trashed photos for good (oldest first). Returns number removed."""
        with self.lock:
            items = self.list_trash()                    # newest first
            drop, keep = items[keep_newest:], items[:keep_newest]
            for ev in drop:
                for ext in MEDIA:
                    (self.trash / f"{ev['id']}{ext}").unlink(missing_ok=True)
            if self.trash_index.exists():
                self._rewrite(self.trash_index,
                              [json.dumps(e, ensure_ascii=False) for e in reversed(keep)])
            return len(drop)

    def auto_empty_trash(self, max_mb, min_free_gb):
        """Empty the trash (oldest first) while it is too big or the card is getting full."""
        removed = 0
        while self.list_trash():
            free_gb = shutil.disk_usage(self.folder).free / 1e9
            if self.trash_bytes() / 1e6 <= max_mb and free_gb >= min_free_gb:
                break
            removed += self.empty_trash(keep_newest=len(self.list_trash()) - 1)
        return removed

    def trash_image_path(self, eid):
        p = self.trash / f"{Path(eid).name}.jpg"
        return p if p.exists() else None

    def image_path(self, eid):
        p = self.folder / f"{Path(eid).name}.jpg"
        return p if p.exists() else None

    def video_path(self, eid, trash=False):
        p = (self.trash if trash else self.folder) / f"{Path(eid).name}.mp4"
        return p if p.exists() else None

    def cleanup(self, days, now=None):
        limit = (now or datetime.now()) - timedelta(days=days)
        removed = 0
        with self.lock:
            for f in [f for ext in MEDIA for f in self.folder.glob(f"*{ext}")]:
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
