import datetime as dt
import importlib.util
import shutil
import wave
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "morgenansage", Path(__file__).parents[1] / "hub" / "morgenansage.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

WETTER = {"text": "Regenschauer", "min": -2, "max": 5, "regen": 70}
TERMINE = [{"titel": "Team-Call", "ganztags": False, "beginn": "14:30"},
           {"titel": "Zahnarzt", "ganztags": False, "beginn": "10:00"},
           {"titel": "Urlaub", "ganztags": True, "beginn": "00:00"},
           {"titel": "Zahnarzt", "ganztags": False, "beginn": "10:00"}]
MORGEN = dt.datetime(2026, 12, 15, 7, 0)  # Dienstag


@pytest.mark.parametrize("titel,name", [
    ("Geburtstag von Tante Gabi", "Tante Gabi"),
    ("Max Mustermann hat Geburtstag", "Max Mustermann"),
    ("Max Mustermann – Geburtstag", "Max Mustermann"),
    ("Anna's Birthday", "Anna"),
    ("Max Mustermann", "Max Mustermann"),
])
def test_geburtstagsname(titel, name):
    assert m.name_aus_geburtstag(titel) == name


def test_termine_sortiert_ohne_doppelte():
    t = m.sortiere_termine(TERMINE)
    assert [x["titel"] for x in t] == ["Urlaub", "Zahnarzt", "Team-Call"]


def test_texte():
    t = m.sortiere_termine(TERMINE)
    vader = m.baue_text("vader", WETTER, t, ["Tante Gabi"], MORGEN)
    assert "Dienstag" in vader and "minus 2 bis 5 Grad" in vader and "Schirm" in vader
    assert "Um 14 Uhr 30: Team-Call." in vader and "Tante Gabi hat heute Geburtstag" in vader
    trooper = m.baue_text("trooper", None, [], [], MORGEN)
    assert "Keine Einsätze" in trooper and "Wetter" not in trooper
    yoda = m.baue_text("yoda", WETTER, t, ["A", "B"], MORGEN)
    assert "Zahnarzt dich erwartet" in yoda
    normal = m.baue_text("normal", WETTER, [], ["A", "B"], MORGEN)
    assert "A und B" in normal


def test_figur_pro_tag_fest():
    tag = dt.date(2026, 12, 15)
    assert m.figur_fuer(tag, "zufall") == m.figur_fuer(tag, "zufall")
    assert m.figur_fuer(tag, "yoda") == "yoda"


def test_fenster():
    e = dict(m.STANDARD)
    assert m.im_fenster(e, MORGEN)
    assert not m.im_fenster(e, MORGEN.replace(hour=12))


@pytest.mark.skipif(not shutil.which("sox") or not (shutil.which("say") or shutil.which("espeak-ng")),
                    reason="SoX oder Sprachausgabe fehlt")
@pytest.mark.parametrize("figur", m.FIGUREN)
def test_ton(tmp_path, figur):
    ziel = tmp_path / "a.wav"
    m.baue_ton(figur, "Guten Morgen.", "Anna", ziel)
    with wave.open(str(ziel)) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (22050, 1, 2)
        assert w.getnframes() > 22050 * 0.5
