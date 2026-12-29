"""End-to-end tests in simulation mode (no hardware). Run: python3 -m pytest -q tests"""
import json
import sys
import threading
import time
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as A          # noqa: E402
import config as C       # noqa: E402
import events as E       # noqa: E402
import led as L          # noqa: E402


@pytest.fixture()
def server(tmp_path):
    cfgp = tmp_path / "config.json"
    C.atomic_write_json(cfgp, {"datenordner": str(tmp_path / "daten"),
                               "kamera": {"leerlauf_aus_sekunden": 1},
                               "radar": {"pause_sekunden": 0},
                               "video": {"vorlauf_sekunden": 0},   # camera only on demand
                               "ntfy": {"kanal": ""}})
    cfg = C.load_config(cfgp)
    box = A.Fanbox(cfg, sim=True)
    box.start()
    srv = A.make_server(0, A.make_handler(box))
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield box, f"http://127.0.0.1:{port}"
    srv.shutdown()
    box.stop()


def get(url, raw=False):
    with urllib.request.urlopen(url, timeout=10) as r:
        data = r.read()
        return (data, r.headers) if raw else json.loads(data)


def post(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body or {}).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())


def test_pages_and_manifest(server):
    _, base = server
    html, h = get(base + "/", raw=True)
    assert b"Fanbox" in html and "text/html" in h["Content-Type"]
    man = get(base + "/manifest.webmanifest")
    assert man["display"] == "standalone"
    icon, h = get(base + "/apple-touch-icon.png", raw=True)
    assert icon[:4] == b"\x89PNG"


def test_status(server):
    _, base = server
    s = get(base + "/api/status")
    assert s["simulation"] and s["scharf"] is True and s["aufnahme"] is False


def test_led_set_validate_and_persist(server):
    box, base = server
    s = post(base + "/api/led", {"effekt": "atmen", "helligkeit": 0.3, "tempo": 0.2})
    assert s["effekt"] == "atmen" and s["helligkeit"] == 0.3
    assert box.state.data["led"]["effekt"] == "atmen"          # saved
    with pytest.raises(urllib.error.HTTPError) as e:
        post(base + "/api/led", {"effekt": "disco"})
    assert e.value.code == 400


def test_presets(server):
    _, base = server
    post(base + "/api/led", {"effekt": "atmen", "farbe": "#00ff00"})
    p = post(base + "/api/led/presets", {"name": "Grün"})
    assert p["Grün"]["effekt"] == "atmen"
    p = post(base + "/api/led/presets", {"name": "Grün", "loeschen": True})
    assert "Grün" not in p


def test_snapshot_turns_recording_indicator_on_then_off(server):
    box, base = server
    jpg, h = get(base + "/api/snapshot", raw=True)
    assert jpg[:2] == b"\xff\xd8" and h["Content-Type"] == "image/jpeg"
    time.sleep(0.2)
    assert box.led.recording == 1 and box.cam.running           # still in idle window
    red = box.led.frame[0]
    assert red[0] > 0 and red[1] == 0 and red[2] == 0            # recording = red ring
    time.sleep(1.6)
    assert box.led.recording == 0 and not box.cam.running        # camera + LED off again


def test_recording_indicator_cannot_be_switched_off(server):
    box, base = server
    post(base + "/api/led", {"effekt": "aus", "helligkeit": 0})
    box.led.recording_begin()
    time.sleep(0.2)
    assert max(c[0] for c in box.led.frame) >= L.MIN_REC_BRIGHTNESS ** 2.2 * 0.69
    box.led.recording_end()


def test_motion_creates_event_with_photo(server):
    box, base = server
    post(base + "/api/events/trigger", {"type": "motion"})
    for _ in range(50):
        evs = get(base + "/api/events")
        if evs:
            break
        time.sleep(0.2)
    assert evs and evs[0]["typ"] == "bewegung" and evs[0]["foto"]
    img, _ = get(f"{base}/api/events/{evs[0]['id']}.jpg", raw=True)
    assert img[:2] == b"\xff\xd8"


def test_disarmed_motion_no_photo(server):
    box, base = server
    post(base + "/api/disarm")
    post(base + "/api/events/trigger", {"type": "motion"})
    time.sleep(1.0)
    assert get(base + "/api/events") == []
    assert get(base + "/api/status")["scharf"] is False


def test_stream_delivers_frames(server):
    _, base = server
    r = urllib.request.urlopen(base + "/stream.mjpg", timeout=10)
    data = b""
    t = time.time()
    while data.count(b"--FRAME") < 3 and time.time() - t < 8:
        data += r.read(2048)
    r.close()
    assert data.count(b"--FRAME") >= 3


def test_shutdown_needs_confirmation(server):
    _, base = server
    with pytest.raises(urllib.error.HTTPError):
        post(base + "/api/shutdown", {})
    assert post(base + "/api/shutdown", {"bestaetigt": True})["ok"]


def test_event_cleanup(tmp_path):
    st = E.EventStore(tmp_path)
    ev = st.add("bewegung", b"\xff\xd8x")
    old = tmp_path / "20200101_120000_000.jpg"
    old.write_bytes(b"x")
    with open(st.index, "a") as f:
        f.write(json.dumps({"id": "20200101_120000_000", "zeit": "2020-01-01T12:00:00"}) + "\n")
    assert st.cleanup(7) == 1 and not old.exists()
    assert [e["id"] for e in st.list()] == [ev["id"]]


def test_config_first_start_creates_secret_channel(tmp_path):
    p = tmp_path / "c.json"
    cfg = C.load_config(p)
    assert p.exists() and cfg["ntfy"]["kanal"].startswith("fanbox-")
    assert C.load_config(p)["ntfy"]["kanal"] == cfg["ntfy"]["kanal"]      # stable


def test_photo_is_saved_as_event(server):
    _, base = server
    ev = post(base + "/api/photo")
    assert ev["typ"] == "foto" and ev["foto"]
    evs = get(base + "/api/events")
    assert evs[0]["id"] == ev["id"]
    img, _ = get(f"{base}/api/events/{ev['id']}.jpg", raw=True)
    assert img[:2] == b"\xff\xd8"


def test_delete_moves_to_trash_and_restore(server):
    _, base = server
    ev = post(base + "/api/photo")
    assert post(base + "/api/events/delete", {"id": ev["id"]})["ok"]
    assert all(e["id"] != ev["id"] for e in get(base + "/api/events"))
    trash = get(base + "/api/trash")
    assert trash[0]["id"] == ev["id"]
    img, _ = get(f"{base}/api/trash/{ev['id']}.jpg", raw=True)
    assert img[:2] == b"\xff\xd8"
    assert get(base + "/api/status")["papierkorb_anzahl"] == 1
    assert post(base + "/api/trash/restore", {"id": ev["id"]})["ok"]
    assert get(base + "/api/events")[0]["id"] == ev["id"] and get(base + "/api/trash") == []
    post(base + "/api/events/delete", {"id": ev["id"]})
    assert post(base + "/api/trash/empty")["geloescht"] == 1
    assert get(base + "/api/trash") == []
    with pytest.raises(urllib.error.HTTPError):
        post(base + "/api/events/delete", {"id": ev["id"]})


def test_auto_empty_trash_keeps_within_limit(tmp_path):
    st = E.EventStore(tmp_path)
    ids = []
    for i in range(5):
        ev = st.add("foto", b"\xff\xd8" + b"x" * 400_000)        # ~0.4 MB each
        ids.append(ev["id"])
        time.sleep(0.002)
    for i in ids:
        st.delete(i)
    assert st.trash_bytes() > 1.9e6
    n = st.auto_empty_trash(max_mb=1.0, min_free_gb=0)
    assert n == 3 and st.trash_bytes() <= 1e6
    assert [e["id"] for e in st.list_trash()] == ids[::-1][:2]     # the two newest survive


# ---------------------------------------------------------------- radar serial protocol
import radar_config as RC   # noqa: E402


class FakeLD2410:
    """Answers like the real radar: ACK = cmd|0x0100 + status 0 (+ data)."""
    def __init__(self):
        self.out, self.gates, self.hold, self.cfg_mode = b"", 6, 5, False

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass

    def reset_input_buffer(self):
        self.out = b""

    def write(self, data):
        acks, _ = RC.parse_acks(data)
        for cmd, val in acks:
            ok = b"\x00\x00"
            if cmd == RC.CMD_ENABLE:
                self.cfg_mode = True
                body = ok + b"\x01\x00\x40\x00"
            elif cmd == RC.CMD_END:
                self.cfg_mode = False
                body = ok
            elif cmd == RC.CMD_SET_RANGE:
                assert self.cfg_mode
                self.gates = int.from_bytes(val[2:6], "little")
                self.hold = int.from_bytes(val[14:18], "little")
                body = ok
            elif cmd == RC.CMD_READ:
                body = ok + bytes([0xAA, 8, self.gates, self.gates]) + bytes(18) + self.hold.to_bytes(2, "little")
            self.out += b"\xF4\xF3\xF2\xF1\x02\x00xx\xF8\xF7\xF6\xF5"     # noise: a data frame
            self.out += RC.frame(cmd | 0x0100, body)

    def read(self, n):
        d, self.out = self.out[:n], self.out[n:]
        return d


def test_radar_config_roundtrip():
    dev = FakeLD2410()
    rc = RC.RadarConfig(opener=lambda: dev)
    assert rc.read()["reichweite_m"] == 4.5
    w = rc.write(3.0, 20)
    assert w == {"reichweite_m": 3.0, "nachlauf_s": 20} and dev.gates == 4 and dev.hold == 20
    r = rc.read()
    assert r["reichweite_m"] == 3.0 and r["nachlauf_s"] == 20 and not dev.cfg_mode


def test_radar_api_sim(server):
    _, base = server
    assert get(base + "/api/radar")["ok"]
    r = post(base + "/api/radar", {"reichweite_m": 2.2, "nachlauf_s": 10})
    assert r["reichweite_m"] == 2.25 and r["nachlauf_s"] == 10


def test_aufnahme_anzeige_einstellbar_aber_nie_aus():
    import led as L
    s = L.LedService(16, sim=True)
    r = s.set_recording(farbe="#00ff00", art="fest", helligkeit=0)
    assert r["helligkeit"] == L.MIN_REC_BRIGHTNESS and r["farbe"] == "#00ff00"
    s.set_recording(farbe="#000000")                     # black would be invisible -> red
    fr = s._recording_frame(0.02)
    assert fr[0][0] > 0 and fr[0][1] == 0
    s.set_recording(farbe="#0000ff", art="puls", tempo=1.0)
    assert all(px[2] > 0 for _ in range(50) for px in [s._recording_frame(0.05)[0]])


def _wait_video(base, timeout=40):
    t0 = time.time()
    while time.time() - t0 < timeout:
        evs = get(base + "/api/events")
        if evs and evs[0].get("video") is True:
            return evs[0]
        time.sleep(0.3)
    return get(base + "/api/events")


@pytest.mark.skipif(not __import__("shutil").which("ffmpeg"), reason="ffmpeg fehlt")
def test_motion_video_with_preroll_and_range(server):
    box, base = server
    box.cfg["video"].update({"vorlauf_sekunden": 2, "nachlauf_sekunden": 0, "max_sekunden": 3, "fps": 5})
    post(base + "/api/arm")
    assert get(base + "/api/status")["vorlauf_aktiv"] is True
    assert box.cam.running                      # camera (and recording light) on while armed
    time.sleep(2.5)                             # pre-roll fills up
    post(base + "/api/events/trigger", {"type": "motion"})
    ev = _wait_video(base)
    assert isinstance(ev, dict) and ev["video"] is True and ev["foto"], ev
    assert ev["dauer_s"] >= 4                   # 2 s before + at least 3 s after the trigger
    data, h = get(f"{base}/api/events/{ev['id']}.mp4", raw=True)
    assert data[4:8] == b"ftyp" and h["Accept-Ranges"] == "bytes"
    req = urllib.request.Request(f"{base}/api/events/{ev['id']}.mp4", headers={"Range": "bytes=0-1"})
    with urllib.request.urlopen(req, timeout=10) as r:
        assert r.status == 206 and r.read() == data[:2]
        assert r.headers["Content-Range"] == f"bytes 0-1/{len(data)}"
    # delete -> trash takes the video along, restore brings it back
    post(base + "/api/events/delete", {"id": ev["id"]})
    assert not (box.events.folder / f"{ev['id']}.mp4").exists()
    assert (box.events.trash / f"{ev['id']}.mp4").exists()
    post(base + "/api/trash/restore", {"id": ev["id"]})
    assert (box.events.folder / f"{ev['id']}.mp4").exists()
    post(base + "/api/disarm")
    assert get(base + "/api/status")["vorlauf_aktiv"] is False
    assert not list(box.events.folder.glob(".clip_*"))


def test_clipwriter_fills_gaps(tmp_path):
    import video as V
    w = V.ClipWriter(tmp_path / "x.mjpg", fps=10)
    w.add(0.0, b"A")
    w.add(0.1, b"B")
    w.add(0.5, b"C")        # camera hiccup: 0.2-0.4 are filled with B
    w.close()
    assert (tmp_path / "x.mjpg").read_bytes() == b"ABBBBC"


@pytest.mark.skipif(not __import__("shutil").which("ffmpeg"), reason="ffmpeg fehlt")
def test_manual_video_button_works_while_disarmed(server):
    box, base = server
    post(base + "/api/disarm")
    r = post(base + "/api/video", {"sekunden": 3})
    assert r["ok"] and r["sekunden"] == 3
    with pytest.raises(urllib.error.HTTPError) as e:      # only one video at a time
        post(base + "/api/video", {"sekunden": 3})
    assert e.value.code == 409
    ev = _wait_video(base)
    assert isinstance(ev, dict) and ev["typ"] == "video" and ev["video"] is True, ev
    assert 3 <= ev["dauer_s"] <= 4


def test_live_single_pictures_for_iphone(server):
    box, base = server
    jpg, h = get(base + "/api/live.jpg", raw=True)
    assert jpg[:2] == b"\xff\xd8" and h["Content-Type"] == "image/jpeg"
    seq = int(h["X-Bild"])
    jpg2, h2 = get(f"{base}/api/live.jpg?nach={seq}", raw=True)
    assert jpg2[:2] == b"\xff\xd8" and int(h2["X-Bild"]) > seq    # always a newer picture
    assert box.cam.running and box.led.recording == 1               # indicator on while watching
    time.sleep(1.6)
    assert not box.cam.running and box.led.recording == 0           # off again after the idle time


def test_update_and_restart_do_nothing_in_simulation(server):
    box, base = server
    assert post(base + "/api/update")["sim"] is True       # never pulls in simulation/tests
    assert post(base + "/api/restart")["sim"] is True
    sw = get(base + "/api/status")["software"]
    assert sw["stand"] and sw["datum"]


def test_self_update_reports_no_change_on_up_to_date_repo(tmp_path, monkeypatch):
    import subprocess
    up, clone = tmp_path / "up", tmp_path / "clone"
    subprocess.run(["git", "init", "-q", "-b", "main", str(up)], check=True)
    for k, v in (("user.email", "t@t"), ("user.name", "t")):
        subprocess.run(["git", "-C", str(up), "config", k, v], check=True)
    (up / "a").write_text("1")
    subprocess.run(["git", "-C", str(up), "add", "a"], check=True)
    subprocess.run(["git", "-C", str(up), "commit", "-qm", "eins"], check=True)
    subprocess.run(["git", "clone", "-q", str(up), str(clone)], check=True)
    monkeypatch.setattr(A, "REPO", clone)
    ok, info = A.self_update()
    assert ok and info["neu"] is False
    (up / "a").write_text("2")
    subprocess.run(["git", "-C", str(up), "commit", "-qam", "zwei"], check=True)
    ok, info = A.self_update()
    assert ok and info["neu"] is True and info["aenderungen"] == ["zwei"]


def test_radar_report_parsing_engineering_and_basic():
    eng = bytes([0x01, 0xAA, 0x03]) + (230).to_bytes(2, "little") + bytes([65]) + \
        (120).to_bytes(2, "little") + bytes([30]) + (230).to_bytes(2, "little") + \
        bytes([8, 8]) + bytes(range(9)) + bytes(range(10, 19)) + bytes([0x55, 0x00])
    basic = bytes([0x02, 0xAA, 0x01]) + (150).to_bytes(2, "little") + bytes([40]) + bytes(5) + bytes([0x55, 0x00])
    pack = lambda b: RC.DATA_HEAD + len(b).to_bytes(2, "little") + b + RC.DATA_TAIL   # noqa: E731
    stream = b"\x00junk" + pack(eng) + RC.frame(0x0161, b"\x00\x00") + pack(basic) + pack(eng)[:7]
    reps, rest = RC.parse_reports(stream)
    assert len(reps) == 2 and rest.startswith(RC.DATA_HEAD)
    e, b = reps
    assert e["zustand"] == 3 and e["bewegung_cm"] == 230 and e["still_staerke"] == 30
    assert e["stufen_bewegung"] == list(range(9)) and e["stufen_still"] == list(range(10, 19))
    assert b["zustand_text"] == "Bewegung" and "stufen_bewegung" not in b


def test_radar_live_view_sim(server):
    _, base = server
    r = get(base + "/api/radar/live")
    assert r["ok"] and len(r["daten"]["stufen_bewegung"]) == 9
    cfg = get(base + "/api/radar")
    assert len(cfg["schwelle_bewegung"]) == 9


class SendOnlyRadar:
    """Radar whose RX line is broken: it keeps sending basic reports, never answers commands."""
    frame = RC.DATA_HEAD + b"\x0d\x00" + bytes([0x02, 0xAA, 0x01]) + (150).to_bytes(2, "little") + \
        bytes([40]) + bytes(5) + bytes([0x55, 0x00]) + RC.DATA_TAIL

    def reset_input_buffer(self):
        pass

    def write(self, data):
        pass

    def read(self, n):
        time.sleep(0.05)
        return self.frame

    def close(self):
        pass


def test_radar_live_shows_basic_data_when_commands_fail():
    live = RC.RadarLive(RC.RadarConfig(opener=SendOnlyRadar))
    t0 = time.time()
    data = None
    while time.time() - t0 < 6 and data is None:
        data, err = live.get()
        time.sleep(0.2)
    assert data and data["bewegung_cm"] == 150 and "stufen_bewegung" not in data
    assert "Pin 8" in data["hinweis"]
    live.wanted_until = 0
