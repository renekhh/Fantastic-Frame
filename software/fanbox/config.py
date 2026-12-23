"""Configuration (device-specific, JSON) and persistent state (atomic writes)."""
import json
import os
import secrets
from pathlib import Path

DEFAULTS = {
    "geraetename": "Fanbox",
    "port": 80,                      # web app: http://fanbox.local  (falls back to 8080)
    "datenordner": "~/fanbox-daten",
    "led": {"anzahl": 16, "farbfolge": "GRB", "spi_bus": 0, "spi_geraet": 0},
    "radar": {"gpio_out": 17, "pause_sekunden": 30, "uart": "/dev/serial0"},
    "kamera": {"breite": 1280, "hoehe": 720, "fps": 15, "leerlauf_aus_sekunden": 8},
    # motion video: frames from `vorlauf` seconds before the radar fired until nobody has been
    # there for `nachlauf` seconds (at most max_sekunden). vorlauf > 0 keeps the camera
    # running (and the recording light on) while the surveillance is switched on.
    "video": {"an": True, "vorlauf_sekunden": 2, "nachlauf_sekunden": 3, "max_sekunden": 60,
              "fps": 10, "breite": 960},
    "speicherdauer_tage": 7,
    "zeitraffer_minuten": 0,         # 0 = off
    # trash: emptied automatically (oldest first) when bigger than max_mb
    # or when less than min_frei_gb is free on the card
    "papierkorb": {"max_mb": 500, "min_frei_gb": 1.0},
    "ntfy": {"server": "https://ntfy.sh", "kanal": ""},   # empty = no push
    "token": "",                     # empty = no password inside the home network
}

CONFIG_PATHS = [Path("/etc/fanbox/config.json"), Path("~/.config/fanbox/config.json").expanduser()]


def _merge(base, extra):
    out = dict(base)
    for k, v in (extra or {}).items():
        out[k] = _merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


def atomic_write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)            # atomic: power cut never leaves a half file


def load_config(path=None):
    """Load config; on first start create the user config with a random ntfy channel."""
    candidates = [Path(path)] if path else CONFIG_PATHS
    for p in candidates:
        if p.exists():
            cfg = _merge(DEFAULTS, json.loads(p.read_text(encoding="utf-8")))
            cfg["_pfad"] = str(p)
            return cfg
    p = candidates[-1]
    cfg = _merge(DEFAULTS, {"ntfy": {"kanal": "fanbox-" + secrets.token_hex(8)}})
    atomic_write_json(p, cfg)
    cfg["_pfad"] = str(p)
    return cfg


def data_dir(cfg):
    d = Path(cfg["datenordner"]).expanduser()
    (d / "ereignisse").mkdir(parents=True, exist_ok=True)
    (d / "zeitraffer").mkdir(parents=True, exist_ok=True)
    return d


class State:
    """Small persistent state: LED settings, presets, armed flag."""

    DEFAULT = {
        "scharf": True,
        "led": {"effekt": "farbe", "helligkeit": 0.5, "tempo": 0.5, "farbe": "#ff6a00"},
        "aufnahme": {"farbe": "#ff0000", "art": "puls", "tempo": 0.5, "helligkeit": 0.35},
        "presets": {
            "Warm": {"effekt": "farbe", "helligkeit": 0.4, "tempo": 0.3, "farbe": "#ff6a00"},
            "Ruhig blau": {"effekt": "atmen", "helligkeit": 0.4, "tempo": 0.2, "farbe": "#2f9bff"},
            "Aus": {"effekt": "aus", "helligkeit": 0.5, "tempo": 0.5, "farbe": "#ffffff"},
        },
    }

    def __init__(self, path):
        self.path = Path(path)
        try:
            self.data = _merge(self.DEFAULT, json.loads(self.path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            self.data = json.loads(json.dumps(self.DEFAULT))

    def save(self):
        atomic_write_json(self.path, self.data)
