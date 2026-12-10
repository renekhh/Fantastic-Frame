"""HLK-LD2410C configuration over the serial line (TX/RX), per Hi-Link serial protocol:
range (max. distance gate, 0.75 m per gate) and hold time ("no one" duration)."""
import threading
import time

HEAD, TAIL = b"\xFD\xFC\xFB\xFA", b"\x04\x03\x02\x01"
GATE_M = 0.75                         # default distance resolution of one gate
CMD_ENABLE, CMD_END = 0x00FF, 0x00FE
CMD_SET_RANGE, CMD_READ = 0x0060, 0x0061


def frame(cmd, value=b""):
    body = cmd.to_bytes(2, "little") + value
    return HEAD + len(body).to_bytes(2, "little") + body + TAIL


def parse_acks(buf):
    """Return (list of (cmd, payload), rest). ACK cmd = request cmd | 0x0100."""
    out = []
    while True:
        i = buf.find(HEAD)
        if i < 0:
            return out, buf[-3:]
        if len(buf) < i + 6:
            return out, buf[i:]
        n = int.from_bytes(buf[i + 4:i + 6], "little")
        end = i + 6 + n + 4
        if len(buf) < end:
            return out, buf[i:]
        body, tail = buf[i + 6:i + 6 + n], buf[i + 6 + n:end]
        buf = buf[end:]
        if tail == TAIL and len(body) >= 2:
            out.append((int.from_bytes(body[:2], "little"), body[2:]))


def gates_for(metres):
    return max(1, min(8, round(metres / GATE_M)))


class RadarConfig:
    def __init__(self, port="/dev/serial0", baud=256000, opener=None):
        self.port, self.baud = port, baud
        self.opener = opener                 # for tests: callable returning a serial-like object
        self.lock = threading.Lock()
        self.error = None

    def _open(self):
        if self.opener:
            return self.opener()
        import serial                        # apt: python3-serial
        return serial.Serial(self.port, self.baud, timeout=0.1)

    def _cmd(self, s, cmd, value=b"", timeout=1.5):
        s.reset_input_buffer()
        s.write(frame(cmd, value))
        buf, t0 = b"", time.monotonic()
        while time.monotonic() - t0 < timeout:
            buf += s.read(64)
            acks, buf = parse_acks(buf)
            for c, payload in acks:
                if c == (cmd | 0x0100):
                    status = int.from_bytes(payload[:2], "little") if len(payload) >= 2 else 1
                    if status != 0:
                        raise RuntimeError(f"Radar lehnt Befehl 0x{cmd:04X} ab")
                    return payload[2:]
        raise TimeoutError("Radar antwortet nicht (TX/RX angeschlossen? Schnittstelle an?)")

    def _session(self, fn):
        with self.lock:
            try:
                with self._open() as s:
                    self._cmd(s, CMD_ENABLE, (1).to_bytes(2, "little"))
                    try:
                        result = fn(s)
                    finally:
                        try:
                            self._cmd(s, CMD_END)
                        except Exception:     # noqa: BLE001
                            pass
                self.error = None
                return result
            except Exception as e:            # noqa: BLE001
                self.error = f"{type(e).__name__}: {e}"
                raise

    def read(self):
        def fn(s):
            p = self._cmd(s, CMD_READ)
            # 0xAA, max gate, max moving gate, max static gate, 9x move sens, 9x static sens, 2 bytes time
            if len(p) < 4 or p[0] != 0xAA:
                raise RuntimeError("unerwartete Antwort")
            move_g, still_g = p[2], p[3]
            hold = int.from_bytes(p[22:24], "little") if len(p) >= 24 else None
            return {"reichweite_m": round(max(move_g, still_g) * GATE_M, 2),
                    "bewegung_m": round(move_g * GATE_M, 2), "still_m": round(still_g * GATE_M, 2),
                    "nachlauf_s": hold}
        return self._session(fn)

    def write(self, reichweite_m, nachlauf_s):
        g = gates_for(reichweite_m)
        hold = max(1, min(600, int(nachlauf_s)))
        value = (b"\x00\x00" + g.to_bytes(4, "little") +      # max moving distance gate
                 b"\x01\x00" + g.to_bytes(4, "little") +      # max static distance gate
                 b"\x02\x00" + hold.to_bytes(4, "little"))    # no-one duration (s)
        self._session(lambda s: self._cmd(s, CMD_SET_RANGE, value))
        return {"reichweite_m": round(g * GATE_M, 2), "nachlauf_s": hold}
