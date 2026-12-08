"""Pinout overview Raspberry Pi Zero 2 W with the Fanbox wiring -> PNG."""
import sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle

PINS = {1: "3V3", 2: "5V", 3: "GPIO2\nSDA", 4: "5V", 5: "GPIO3\nSCL", 6: "GND", 7: "GPIO4",
        8: "GPIO14\nTXD", 9: "GND", 10: "GPIO15\nRXD", 11: "GPIO17", 12: "GPIO18\nPWM",
        13: "GPIO27", 14: "GND", 15: "GPIO22", 16: "GPIO23", 17: "3V3", 18: "GPIO24",
        19: "GPIO10\nMOSI", 20: "GND", 21: "GPIO9\nMISO", 22: "GPIO25", 23: "GPIO11\nSCLK",
        24: "GPIO8\nCE0", 25: "GND", 26: "GPIO7\nCE1", 27: "ID_SD", 28: "ID_SC", 29: "GPIO5",
        30: "GND", 31: "GPIO6", 32: "GPIO12", 33: "GPIO13", 34: "GND", 35: "GPIO19",
        36: "GPIO16", 37: "GPIO26", 38: "GPIO20", 39: "GND", 40: "GPIO21"}
USED = {2: ("LED-Ring 5V", "rot"), 6: ("LED-Ring GND", "weiß"), 19: ("LED-Ring DIN", "grün"),
        4: ("Radar VCC", ""), 9: ("Radar GND", ""), 11: ("Radar OUT", ""),
        8: ("→ Radar RX", ""), 10: ("← Radar TX", "")}

LABEL_POS = {2: (2, 93), 4: (22, 85), 6: (42, 93), 8: (60, 85), 10: (82, 93),
             9: (22, 33), 11: (46, 25), 19: (76, 33)}


def colour(label):
    if label.startswith("5V"): return "#e53935"
    if label.startswith("3V3"): return "#fb8c00"
    if label.startswith("GND"): return "#212121"
    if label.startswith("ID_"): return "#9e9e9e"
    return "#43a047"

fig, ax = plt.subplots(figsize=(16, 9))
ax.set_xlim(-12, 165); ax.set_ylim(-48, 100); ax.set_aspect("equal"); ax.axis("off")
# board 65 x 30 mm, scaled x2
ax.add_patch(FancyBboxPatch((0, 0), 130, 60, boxstyle="round,pad=0,rounding_size=6",
                            fc="#1b5e20", ec="#0b3d10", lw=2))
for x, y in ((7, 7), (123, 7), (7, 53), (123, 53)):
    ax.add_patch(Circle((x, y), 2.75, fc="#c8a24a", ec="k", lw=0.5))
ax.add_patch(Rectangle((-4, 18), 14, 24, fc="#bdbdbd", ec="k"))           # microSD
ax.text(3, 30, "microSD", rotation=90, ha="center", va="center", fontsize=8)
for x, w, name in ((24.8 - 11, 22, "Mini-HDMI"), (82.8 - 8, 16, "USB (Daten)"),
                   (108 - 8, 16, "PWR IN\n(Netzteil)")):
    ax.add_patch(Rectangle((x, -4), w, 9, fc="#bdbdbd", ec="k"))
    ax.text(x + w / 2, -9, name, ha="center", va="top", fontsize=9)
ax.add_patch(Rectangle((124, 18), 8, 24, fc="#424242", ec="k"))           # camera
ax.text(137, 30, "Kamera-\nanschluss", ha="left", va="center", fontsize=9)
ax.text(85, 12, "Raspberry Pi Zero 2 WH\n(Ansicht von oben)", ha="center", va="center",
        color="white", fontsize=12, weight="bold")

# header: 20 columns, pin pitch 2.54 mm -> 5.08 units; odd pins inner (lower) row
x0, yo, yi = 16.5, 56, 50.9
for p, lab in PINS.items():
    col = (p - 1) // 2
    x = x0 + col * 5.08
    y = yi if p % 2 else yo
    used = p in USED
    ax.add_patch(Rectangle((x - 2.2, y - 2.2), 4.4, 4.4, fc=colour(lab),
                           ec="yellow" if used else "#555", lw=3 if used else 0.6, zorder=3))
    ax.text(x, y, str(p), ha="center", va="center", fontsize=6.5, color="white",
            weight="bold", zorder=4)
    # labels: even pins above, odd pins below the header
    if p % 2 == 0:
        ax.text(x, yo + 4, lab, ha="center", va="bottom", fontsize=6.5, rotation=90)
    else:
        ax.text(x, yi - 4, lab, ha="center", va="top", fontsize=6.5, rotation=90, color="white")
    if used:
        name, wire = USED[p]
        txt = name + (f" ({wire})" if wire else "")
        tx, ty = LABEL_POS[p]
        top = p % 2 == 0
        c = "#b71c1c" if top else "#fff59d"
        ax.annotate(txt, (x, (yo + 2.2) if top else (yi - 2.2)), xytext=(tx, ty),
                    ha="center", va="center", fontsize=9, weight="bold", color=c,
                    arrowprops=dict(arrowstyle="-", color=c, lw=1.2))

# legend
items = [("#e53935", "5V (direkt vom Netzteil)"), ("#fb8c00", "3,3V"), ("#212121", "GND / Minus"),
         ("#43a047", "GPIO (Signal-Pins, 3,3-V-Logik!)"), ("#9e9e9e", "reserviert"),
         ("white", "gelber Rahmen = im Fanbox-Projekt belegt")]
for i, (c, t) in enumerate(items):
    ax.add_patch(Rectangle((140, 70 - i * 7), 4, 4, fc=c, ec="yellow" if c == "white" else "k",
                           lw=3 if c == "white" else 0.5))
    ax.text(146, 72 - i * 7, t, va="center", fontsize=9)
ax.text(65, -22, "Pin 1 = unten links an der Stiftleiste (quadratisches Lötauge). "
        "Ungerade Pins: untere Reihe · gerade Pins: obere Reihe (Platinenrand).\n"
        "Achtung: GPIO-Pins vertragen nur 3,3 V – niemals 5V an einen GPIO-Pin anschließen.",
        ha="center", va="top", fontsize=10)
ax.set_title("Pinbelegung Raspberry Pi Zero 2 WH – Fanbox-Kamera", fontsize=15, weight="bold")
fig.savefig(sys.argv[1], dpi=130, bbox_inches="tight")
print("ok")
