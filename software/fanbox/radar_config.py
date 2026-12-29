"""HLK-LD2410C configuration over the serial line (TX/RX), per Hi-Link serial protocol:
range (max. distance gate, 0.75 m per gate) and hold time ("no one" duration).
Also the live view: in "engineering mode" the radar reports the signal strength of every
distance gate about 10 times a second."""
import threading
import time

HEAD, TAIL = b"\xFD\xFC\xFB\xFA", b"\x04\x03\x02\x01"
GATE_M = 0.75                         # default distance resolution of one gate
CMD_ENABLE, CMD_END = 0x00FF, 0x00FE
CMD_SET_RANGE, CMD_READ = 0x0060, 0x0061
CMD_ENG_ON, CMD_ENG_OFF = 0x0062, 0x0063
DATA_HEAD, DATA_TAIL = b"\xF4\xF3\xF2\xF1", b"\xF8\xF7\xF6\xF5"
STATES = {0: "niemand", 1: "Bewegung", 2: "ruhende Person", 3: "Bewegung + ruhende Person"}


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


def parse_report(body):
    """One data frame body -> dict (None if it is not a target report).
    Layout: type (1 = engineering, 2 = basic), 0xAA, state, moving dist (cm, 2 bytes),
    moving energy, static dist (2), static energy, detection dist (2)
    [engineering: max moving gate N, max static gate M, N+1 moving energies, M+1 static energies]"""
    if len(body) < 11 or body[1] != 0xAA:
        return None
    u16 = lambda i: int.from_bytes(body[i:i + 2], "little")      # noqa: E731
    d = {"zustand": body[2], "zustand_text": STATES.get(body[2], "?"),
         "bewegung_cm": u16(3), "bewegung_staerke": body[5],
         "still_cm": u16(6), "still_staerke": body[8], "abstand_cm": u16(9)}
    if body[0] == 0x01 and len(body) >= 13:
        n, m = body[11], body[12]
        if len(body) >= 13 + n + 1 + m + 1:
            d["stufen_bewegung"] = list(body[13:13 + n + 1])
            d["stufen_still"] = list(body[13 + n + 1:13 + n + 1 + m + 1])
    return d


def parse_reports(buf):
    """Return (list of reports, rest) from the continuous data stream."""
    out = []
    while True:
        i = buf.find(DATA_HEAD)
        if i < 0:
            return out, buf[-3:]
        if len(buf) < i + 6:
            return out, buf[i:]
        n = int.from_bytes(buf[i + 4:i + 6], "little")
        end = i + 6 + n + 4
        if n > 200:                          # garbage, skip this head
            buf = buf[i + 4:]
            continue
        if len(buf) < end:
            return out, buf[i:]
        body, tail = buf[i + 6:i + 6 + n], buf[i + 6 + n:end]
        buf = buf[end:]
        if tail == DATA_TAIL:
            r = parse_report(body)
            if r:
                out.append(r)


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
                    "nachlauf_s": hold, "stufe_m": GATE_M,
                    # per gate: signal strength (0-100) from which the radar counts it as a person
                    "schwelle_bewegung": list(p[4:13]) if len(p) >= 13 else None,
                    "schwelle_still": list(p[13:22]) if len(p) >= 22 else None}
        return self._session(fn)

    def write(self, reichweite_m, nachlauf_s):
        g = gates_for(reichweite_m)
        hold = max(1, min(600, int(nachlauf_s)))
        value = (b"\x00\x00" + g.to_bytes(4, "little") +      # max moving distance gate
                 b"\x01\x00" + g.to_bytes(4, "little") +      # max static distance gate
                 b"\x02\x00" + hold.to_bytes(4, "little"))    # no-one duration (s)
        self._session(lambda s: self._cmd(s, CMD_SET_RANGE, value))
        return {"reichweite_m": round(g * GATE_M, 2), "nachlauf_s": hold}


class RadarLive:
    """Reads the radar's report stream while somebody watches the live view (started on
    demand, stops ~8 s after the last request and switches engineering mode off again)."""

    def __init__(self, cfg):
        self.cfg = cfg
        self.latest, self.t_latest = None, 0.0
        self.wanted_until = 0.0
        self.thread = None
        self.error = None
        self.hint = None          # e.g. radar sends, but does not take commands (RX line)

    def get(self):
        self.wanted_until = time.time() + 8
        if not (self.thread and self.thread.is_alive()):
            self.thread = threading.Thread(target=self._run, daemon=True)
            self.thread.start()
        fresh = self.latest if time.time() - self.t_latest < 2 else None
        if fresh is not None:
            return dict(fresh, hinweis=self.hint), None
        return None, self.error

    def _engineering(self, s, on):
        with self.cfg.lock:
            self.cfg._cmd(s, CMD_ENABLE, (1).to_bytes(2, "little"))
            try:
                self.cfg._cmd(s, CMD_ENG_ON if on else CMD_ENG_OFF)
            finally:
                self.cfg._cmd(s, CMD_END)

    def _try_engineering(self, s):
        try:
            self._engineering(s, True)
            self.hint = None
            return True
        except Exception as e:                   # noqa: BLE001
            # the report stream (radar TX -> Pi) may still work: show at least that
            self.hint = ("Nur Grunddaten: das Radar sendet, nimmt aber keine Befehle an "
                         f"({type(e).__name__}). Leitung Pi Pin 8 -> RX am Radar pruefen.")
            return False

    def _run(self):
        s = None
        try:
            s = self.cfg._open()
            self.error = None
            buf, last_on = b"", 0.0
            eng_ok = self._try_engineering(s)
            last_on = time.time()
            while time.time() < self.wanted_until:
                with self.cfg.lock:              # settings may be written meanwhile
                    chunk = s.read(256)
                buf += chunk
                reports, buf = parse_reports(buf)
                if reports:
                    self.latest, self.t_latest = reports[-1], time.time()
                    # back to basic reports (e.g. after saving settings) -> switch on again;
                    # if the radar does not answer at all, only retry every 30 s
                    if "stufen_bewegung" not in reports[-1] and time.time() - last_on > (3 if eng_ok else 30):
                        eng_ok = self._try_engineering(s)
                        last_on = time.time()
                elif not chunk:
                    time.sleep(0.02)
        except Exception as e:                   # noqa: BLE001
            self.error = f"{type(e).__name__}: {e}"
        finally:
            if s is not None:
                try:
                    self._engineering(s, False)
                except Exception:                # noqa: BLE001
                    pass
                try:
                    s.close()
                except Exception:                # noqa: BLE001
                    pass
