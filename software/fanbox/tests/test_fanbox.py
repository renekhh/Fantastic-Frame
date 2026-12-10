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
    s = post(base + "/api/led", {"effekt": "kerze", "helligkeit": 0.3, "tempo": 0.2})
    assert s["effekt"] == "kerze" and s["helligkeit"] == 0.3
    assert box.state.data["led"]["effekt"] == "kerze"          # saved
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
