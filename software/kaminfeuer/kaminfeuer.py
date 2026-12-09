#!/usr/bin/env python3
"""
Kaminfeuer / Kerze / Glut fuer einen WS2812B-LED-Ring am Raspberry Pi (Zero 2 W).

Anschluss (siehe ergebnisse/etappe-1/README.md):
    Ring 5V  -> Pi Pin 2  (5V)
    Ring GND -> Pi Pin 6  (GND)
    Ring DIN -> Pi Pin 19 (GPIO10 / SPI MOSI)

Start:
    python3 kaminfeuer.py                 # Kaminfeuer
    python3 kaminfeuer.py --modus kerze   # ruhige Kerze
    python3 kaminfeuer.py --modus glut    # glimmende Glut
    python3 kaminfeuer.py --test          # Farbtest: rot, gruen, blau, weiss
    python3 kaminfeuer.py --vorschau      # ohne Hardware, Anzeige im Terminal
Beenden mit Strg+C (LEDs gehen dann aus).

The LEDs are driven through the SPI hardware (spidev): every WS2812 bit is sent as
3 SPI bits at 2.4 MHz (1 -> 110, 0 -> 100). This gives exact timing on Linux,
the same method rpi_ws281x uses in its SPI mode. Needs SPI enabled and a fixed
core clock (core_freq=250 in config.txt) - install.sh does both.
"""
import argparse
import math
import random
import signal
import sys
import time

SPI_HZ = 2_400_000
GAMMA = 2.2


# ----------------------------------------------------------------------------- output
class SpiRing:
    """WS2812/WS2812B ring on /dev/spidev0.0 (GPIO10)."""

    def __init__(self, count, order="GRB"):
        import spidev  # installed via apt: python3-spidev
        self.count = count
        self.order = order
        self.spi = spidev.SpiDev()
        self.spi.open(0, 0)
        self.spi.max_speed_hz = SPI_HZ
        self.spi.mode = 0
        # 3 SPI bits per data bit -> lookup table: one data byte -> 3 SPI bytes
        self._lut = [encode_byte(b) for b in range(256)]

    def show(self, pixels):
        buf = bytearray(b"\x00" * 4)            # leading low level
        for (r, g, b) in pixels:
            ch = {"R": r, "G": g, "B": b}
            for c in self.order:
                buf += self._lut[ch[c]]
        buf += b"\x00" * 40                      # > 50 us reset (latch)
        self.spi.writebytes2(buf)

    def close(self):
        self.show([(0, 0, 0)] * self.count)
        self.spi.close()


class TerminalRing:
    """Preview without hardware: one coloured block per LED (ANSI true colour)."""

    def __init__(self, count, order="GRB"):
        self.count = count

    def show(self, pixels):
        sc = lambda v: to_screen(v / 255)
        line = "".join(f"\x1b[48;2;{sc(r)};{sc(g)};{sc(b)}m  \x1b[0m" for (r, g, b) in pixels)
        sys.stdout.write("\r" + line)
        sys.stdout.flush()

    def close(self):
        sys.stdout.write("\n")


def encode_byte(value):
    """WS2812 byte -> 3 SPI bytes (MSB first, 1 -> 110, 0 -> 100)."""
    bits = 0
    for i in range(7, -1, -1):
        bits = (bits << 3) | (0b110 if (value >> i) & 1 else 0b100)
    return bytes([(bits >> 16) & 0xFF, (bits >> 8) & 0xFF, bits & 0xFF])


# ----------------------------------------------------------------------------- effects
def to_led(x, brightness=1.0):
    """Linear light 0..1 (x perceptual brightness 0..1) -> LED value 0..255.
    WS2812 PWM is linear in light, the eye is not: the brightness knob is gamma-mapped."""
    x = max(0.0, min(1.0, x)) * (max(0.0, min(1.0, brightness)) ** GAMMA)
    return int(round(x * 255))


def to_screen(x):
    """Linear light -> screen value (for the preview only)."""
    return int(round(max(0.0, min(1.0, x)) ** (1 / GAMMA) * 255))


# fire palette in LINEAR light (what the LED emits), heat -> (r, g, b)
PALETTE = [
    (0.00, (0.000, 0.000, 0.000)),
    (0.25, (0.060, 0.002, 0.000)),   # dark ember
    (0.45, (0.350, 0.020, 0.000)),   # deep red
    (0.65, (1.000, 0.090, 0.000)),   # red-orange
    (0.82, (1.000, 0.230, 0.005)),   # orange
    (0.95, (1.000, 0.420, 0.040)),   # yellow-orange
    (1.10, (1.000, 0.650, 0.160)),   # bright yellow tip
]


def fire_colour(heat):
    """Heat 0..1.1 -> linear RGB 0..1 (interpolated palette)."""
    if heat <= PALETTE[0][0]:
        return PALETTE[0][1]
    for (h0, c0), (h1, c1) in zip(PALETTE, PALETTE[1:]):
        if heat <= h1:
            t = (heat - h0) / (h1 - h0)
            return tuple(a + (b - a) * t for a, b in zip(c0, c1))
    return PALETTE[-1][1]


class Fire:
    """Smoothed random 'heat' per LED, global flicker, occasional flare-ups."""

    PRESETS = {
        #         base  spread speed  flare  global  bottom
        "kamin": (0.70, 0.42, 0.45, 0.030, 0.08, 0.12),
        "kerze": (0.86, 0.10, 0.10, 0.006, 0.05, 0.0),
        "glut":  (0.46, 0.14, 0.05, 0.003, 0.05, 0.06),
    }

    def __init__(self, count, mode="kamin", bottom_index=None, seed=None, tempo=0.5):
        # tempo < 1 = slower, calmer flames; 1.0 = original speed
        self.tempo = max(0.1, min(3.0, tempo))
        self.n = count
        self.rng = random.Random(seed)
        (self.base, self.spread, self.speed, self.flare_p,
         self.global_amp, self.bottom_boost) = self.PRESETS[mode]
        self.heat = [self.base] * count
        self.target = [self.base] * count
        self.flare = [0.0] * count
        self.t = 0.0
        # LEDs near the bottom of the ring burn hotter (fire sits on the "logs")
        b = count * 3 // 4 if bottom_index is None else bottom_index
        self.pos_boost = [
            self.bottom_boost * (0.5 + 0.5 * math.cos(2 * math.pi * (i - b) / count))
            for i in range(count)
        ]

    def step(self, dt):
        dt *= self.tempo
        self.t += dt
        # slow "breathing" + fast flicker of the whole fire
        g = (self.global_amp * math.sin(self.t * 1.7)
             + self.global_amp * 0.6 * math.sin(self.t * 4.3 + 1.0)
             + self.rng.uniform(-self.global_amp, self.global_amp) * 0.5)
        out = []
        for i in range(self.n):
            if self.rng.random() < self.speed * dt * 30:
                self.target[i] = self.base + self.rng.uniform(-self.spread, self.spread) * 0.8
            if self.rng.random() < self.flare_p * dt * 30:
                self.flare[i] = self.rng.uniform(0.25, 0.45)
            # neighbours pull each other -> flames move around the ring
            nb = (self.heat[i - 1] + self.heat[(i + 1) % self.n]) / 2
            k = min(1.0, dt * 6.0)
            self.heat[i] += (self.target[i] - self.heat[i]) * k + (nb - self.heat[i]) * k * 0.3
            self.flare[i] *= math.exp(-dt * 5.0)
            h = self.heat[i] + self.flare[i] + self.pos_boost[i] + g
            out.append(fire_colour(h))
        return out


def colour_test(ring, count, brightness):
    """Red, green, blue, white for 1.5 s each - checks wiring and colour order."""
    for name, c in (("ROT", (1, 0, 0)), ("GRUEN", (0, 1, 0)), ("BLAU", (0, 0, 1)),
                    ("WEISS", (1, 1, 1))):
        print(f"\nAlle LEDs sollten jetzt {name} leuchten ...")
        px = tuple(to_led(v, brightness) for v in c)
        ring.show([px] * count)
        time.sleep(1.5)
    print("\nLauflicht: eine LED wandert im Kreis ...")
    for i in range(count * 2):
        px = [(0, 0, 0)] * count
        px[i % count] = (to_led(1.0, brightness), to_led(0.25, brightness), 0)
        ring.show(px)
        time.sleep(0.08)


# ----------------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description="Kaminfeuer fuer WS2812B-LED-Ring")
    ap.add_argument("--modus", choices=sorted(Fire.PRESETS), default="kamin")
    ap.add_argument("--leds", type=int, default=16, help="Anzahl LEDs (Standard 16)")
    ap.add_argument("--helligkeit", type=float, default=0.5,
                    help="0.05 ... 1.0 (Standard 0.5 - schont Netzteil und Augen)")
    ap.add_argument("--unten", type=int, default=None,
                    help="Nummer der LED, die unten sitzt (dort brennt es heller)")
    ap.add_argument("--farbfolge", default="GRB", help="GRB (Standard) oder RGB")
    ap.add_argument("--tempo", type=float, default=0.5,
                    help="Geschwindigkeit: 0.2 = sehr ruhig, 0.5 = Standard, 1.0 = schnell")
    ap.add_argument("--fps", type=int, default=50)
    ap.add_argument("--test", action="store_true", help="Farbtest statt Feuer")
    ap.add_argument("--vorschau", action="store_true", help="ohne Hardware, im Terminal")
    a = ap.parse_args(argv)

    brightness = max(0.05, min(1.0, a.helligkeit))
    ring_cls = TerminalRing if a.vorschau else SpiRing
    try:
        ring = ring_cls(a.leds, a.farbfolge.upper())
    except (ImportError, FileNotFoundError, PermissionError) as e:
        print(f"LED-Ring nicht erreichbar ({e}).\n"
              "Ist SPI eingeschaltet? -> install.sh ausfuehren und neu starten.\n"
              "Zum Ausprobieren ohne Ring: --vorschau")
        return 1

    stop = {"now": False}
    signal.signal(signal.SIGTERM, lambda *_: stop.update(now=True))
    try:
        if a.test:
            colour_test(ring, a.leds, brightness)
            return 0
        fire = Fire(a.leds, a.modus, a.unten, tempo=a.tempo)
        dt = 1.0 / a.fps
        print(f"{a.modus.capitalize()} laeuft - beenden mit Strg+C")
        nxt = time.monotonic()
        while not stop["now"]:
            px = [tuple(to_led(c, brightness) for c in rgb) for rgb in fire.step(dt)]
            ring.show(px)
            nxt += dt
            time.sleep(max(0.0, nxt - time.monotonic()))
    except KeyboardInterrupt:
        pass
    finally:
        ring.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
