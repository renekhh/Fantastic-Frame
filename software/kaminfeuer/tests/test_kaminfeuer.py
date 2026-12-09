import sys, types
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kaminfeuer as k


def decode(spi_bytes):
    """SPI bytes -> WS2812 bytes (inverse of encode_byte)."""
    bits = "".join(f"{b:08b}" for b in spi_bytes)
    out = []
    for i in range(0, len(bits), 24):
        sym = bits[i:i + 24]
        val = 0
        for j in range(0, 24, 3):
            s = sym[j:j + 3]
            assert s in ("110", "100"), s
            val = (val << 1) | (s == "110")
        out.append(val)
    return out


def test_encode_roundtrip():
    for v in range(256):
        assert decode(k.encode_byte(v)) == [v]


def test_spi_frame_grb_order(monkeypatch):
    sent = {}
    class FakeSpi:
        def open(self, *a): pass
        def writebytes2(self, b): sent["b"] = bytes(b)
        def close(self): pass
    monkeypatch.setitem(sys.modules, "spidev", types.SimpleNamespace(SpiDev=FakeSpi))
    ring = k.SpiRing(2)
    ring.show([(10, 20, 30), (255, 0, 1)])
    payload = sent["b"][4:4 + 2 * 9]
    assert decode(payload) == [20, 10, 30, 0, 255, 1]      # GRB
    assert sent["b"][-40:] == b"\x00" * 40                  # reset/latch


def test_fire_stays_in_range():
    for mode in k.Fire.PRESETS:
        f = k.Fire(16, mode, seed=1)
        for _ in range(3000):
            for r, g, b in f.step(0.02):
                assert 0 <= r <= 1 and 0 <= g <= 1 and 0 <= b <= 1


def test_fire_flickers():
    f = k.Fire(16, "kamin", seed=2, tempo=1.0)
    vals = [f.step(0.02)[0][0] for _ in range(500)]
    assert max(vals) - min(vals) > 0.3       # visibly alive


def test_tempo_slows_down():
    def change(tempo):
        f = k.Fire(16, "kamin", seed=5, tempo=tempo)
        prev, tot = f.step(0.02)[0][0], 0.0
        for _ in range(1000):
            v = f.step(0.02)[0][0]; tot += abs(v - prev); prev = v
        return tot
    assert change(0.3) < change(1.0)
