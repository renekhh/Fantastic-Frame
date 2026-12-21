"""
Fanbox camera conversion – parametric 3D-printable parts (CadQuery).

Run:   pip install cadquery
       python cad/halterungen/src/fanbox_teile.py
Output: cad/halterungen/<part>.stl  (print orientation, flat side down)
        cad/halterungen/<part>.step (print orientation)
        cad/halterungen/baugruppe/<part>_eingebaut.step (positioned in frame coordinates,
        for collision checks against the housing STEP)

Frame coordinate system (same as cad/analyse/ANALYSE.md):
  origin = frame centre, X = left/right, Y+ = up, Z+ = towards the viewer.

All values in mm. Values marked ANNAHME come from datasheets/memory and must be
checked against the real parts (print 'testteil' first!).
"""
from pathlib import Path
import cadquery as cq

OUT = Path(__file__).resolve().parents[1]

# ---------------------------------------------------------------- tolerances
FIT = 0.25            # general clearance for printed fits (Bambu X1C, PETG)
# v3: all screw holes ~0.2-0.4 mm larger - printed small holes come out undersized
# (feedback from the first print: screws did not go in)

# ---------------------------------------------------------------- housing (from STEP)
Z_FRONT_TOP = 1.74          # top of the original 0.5 mm front plate
TAPE = 0.5                  # double-sided tape under the acrylic  (ANNAHME)
Z_ACRYL_BACK = Z_FRONT_TOP + TAPE   # back face of the 2 mm acrylic motif plate

SPK_BOSSES = [(0.0, 44.45), (0.0, -28.5)]   # old speaker bosses on back housing
Z_SPK_BOSS_TOP = -27.65                     # top face of those bosses
SPK_SCREW_HOLE = 3.4                        # clearance for original M2.6 x 10 screws

PCB_SCREW_BOSSES = [(106.3, -40.5), (106.3, -67.5)]  # flat bosses -> original 1.7 x 5 screws
PCB_PIN_BOSSES = [(74.0, -40.5), (74.0, -67.5)]      # bosses with a 2 mm locating pin on top
PIN_CLEAR = (7.0, 5.0)                                # window in the plate for those pins
Z_PCB_BOSS_TOP = -27.18
PCB_SCREW_HOLE = 2.5                        # clearance for original 1.7 x 5 screws

# ---------------------------------------------------------------- Camera Module 3 (Wide)
CAM_W, CAM_H = 25.0, 24.0                   # PCB size (ANNAHME: official drawing)
CAM_LENS_FROM_TOP = 14.5
#   v7, measured on the real board (photo): the lens centre is 14.5 mm below the top edge
#   (top = edge WITHOUT the flat cable), i.e. level with the lower pair of holes; the other
#   pair is 12.5 mm higher, 2 mm below the top edge. Hole pattern 21 x 12.5 mm, given
#   relative to the LENS centre.
#   v1-v5: rows at 0 / -10.5 (wrong direction and spacing) -> lens ~12 mm too low, board
#   crooked. v6: assumed lens 9.5 mm from the top - also wrong.
CAM_HOLES = [(-10.5, 0.0), (10.5, 0.0), (-10.5, 12.5), (10.5, 12.5)]
CAM_HEIGHT = 12.4             # Camera Module 3 Wide: 25 x 24 x 12.4 mm (standard: 11.5)
CAM_PILOT = 2.0               # pilot hole for M2 x 6 screws (self-tapping into PETG)
CAM_STANDOFF = 3.0            # room for the FPC connector on the back side
LENS_GAP = 1.5                # lens front -> acrylic back, bridged by a foam ring

# ---------------------------------------------------------------- LED ring (WS2812/WS2813, 16 LED)
RING_OD, RING_ID = 48.0, 31.1     # TOPXCDZ 16-LED ring (Amazon B0DZD9XC6V): 48 / 31.1 mm, PCB 7.5 mm (listing)
                                 # measure yours and re-run if different!
#   Alternative without soldering: Seeed Grove RGB LED Ring 16x WS2813 Mini (104020171),
#   outer diameter 58 mm (inner: measure) -> change RING_OD/RING_ID and re-run this script.
RING_THK = 3.2                   # PCB + LEDs
RING_LIP = 1.2                   # v10: lip beside the ring PCB (PCB ~1.6 mm, stays below the LEDs)
RING_POST_R = (RING_OD + RING_ID) / 4      # posts sit under the ring PCB
RING_POST_ANGLES = (0, 180, 210, 330)      # deg; v7: the board reaches 14.5 mm above the lens, posts at
#   60/120 deg would touch it; straight below stays free for the FPC (v10: 210/330 clear the notch)
Z_RING_TOP = Z_ACRYL_BACK - 1.5            # LEDs 1.5 mm behind the acrylic

# ---------------------------------------------------------------- Radar HLK-LD2410C
RADAR_W, RADAR_H = 22.0, 16.0    # HLK-LD2410C, 16 x 22 mm per Hi-Link manual v1.00
RADAR_CENTER = (66.0, 20.0)      # v9: beside the camera (Pi side), behind the frame's front plate
Z_RADAR_FRONT = -6.0             # v9: >= 2 mm behind the lowest rib under the frame plate (-3.8)
Z_RADAR_FLOOR = -38.15           # back-wall floor under the radar holder (flat there, from STEP)
#   v1-v8 had the radar in a holder on the camera head, inside the frame's round opening; with
#   the real parts the frame no longer closed. The 24 GHz radar sees through the plastic.
RADAR_PCB = 1.0

# ---------------------------------------------------------------- Raspberry Pi Zero 2 WH
PI_L, PI_W = 65.0, 30.0
PI_HOLE_DX, PI_HOLE_DY = 58.0, 23.0
PI_PILOT = 2.4                   # pilot for M2.5 x 8 screws into PETG
PI_STANDOFF = 4.0
PI_CENTER = (86.0, -33.5)        # v5: Pi lies crosswise - long side along X, camera socket
                                 # (CSI) facing -X towards the camera, so the flat cable runs
                                 # straight in; GPIO header along -Y, USB/power along +Y
                                 # (fixed in v11: with the components facing the front and the camera
                                 #  socket at -X the header can only be at -Y; the plate is symmetric)
PI_PWR_X = -21.5                 # power socket: 11 mm from the CSI end (relative to centre)
                                 # (kept clear of the frame screw boss at (88, -88))

# =====================================================================================
def _z_levels():
    z_lens = Z_ACRYL_BACK - LENS_GAP
    z_cam_pcb = z_lens - CAM_HEIGHT
    z_head_top = z_cam_pcb - CAM_STANDOFF
    z_head_bot = z_head_top - HEAD_T
    return z_lens, z_cam_pcb, z_head_top, z_head_bot


HEAD_T = 3.0
PLUG_ZONE = 5.5                 # strip along the radar's header edge kept free for plugs
KABEL_SCHLITZ_B = 20.0          # camera flat cable is 16 mm wide
HEAD_SCREWS = [(-6.0, -3.0), (6.0, -3.0), (0.0, 16.0)]   # v4: 3rd screw moved from under the radar   # M2.5 x 8, head -> base flange
HEAD_SCREW_CLEAR = 3.3
BASE_RIB_Y = (-12.0, 20.0)        # v4: ends before the radar plug window        # rib/flange stay clear of both boss screws (screwdriver access)


def kamera_sockel():
    """Base: bridge screwed onto the 2 old speaker bosses (original M2.6 x 10 screws),
    vertical rib and a chamfered flange on top. Printed as installed, no supports."""
    _, _, _, z_head_bot = _z_levels()
    bridge_t = 4.0
    z_bridge_top = Z_SPK_BOSS_TOP + bridge_t
    y0, y1 = SPK_BOSSES[1][1] - 5.0, SPK_BOSSES[0][1] + 5.0
    bridge = (cq.Workplane("XY").workplane(offset=Z_SPK_BOSS_TOP)
              .center(0, (y0 + y1) / 2).rect(12, y1 - y0).extrude(bridge_t))
    for (x, y) in SPK_BOSSES:
        bridge = bridge.cut(cq.Workplane("XY").workplane(offset=Z_SPK_BOSS_TOP - 1)
                            .center(x, y).circle(SPK_SCREW_HOLE / 2).extrude(bridge_t + 2))
    ry0, ry1 = BASE_RIB_Y
    flange_t = 3.0
    z_fl_bot = z_head_bot - flange_t
    rib = (cq.Workplane("XY").workplane(offset=z_bridge_top)
           .center(0, (ry0 + ry1) / 2).rect(8, ry1 - ry0).extrude(z_fl_bot - z_bridge_top))
    # flange 20 mm wide with 45 deg chamfers underneath (printable without supports)
    ch = 6.0
    flange = (cq.Workplane("YZ").workplane(offset=-10)
              .polyline([(ry0, z_fl_bot - ch), (ry1, z_fl_bot - ch), (ry1, z_head_bot), (ry0, z_head_bot)])
              .close().extrude(20))
    wedge_cut = None
    for sgn in (-1, 1):   # cut the lower outer corners at 45 deg
        w = (cq.Workplane("XZ").workplane(offset=-ry1 - 1)
             .polyline([(sgn * 4, z_fl_bot - ch - 0.01), (sgn * 10.01, z_fl_bot - ch - 0.01),
                        (sgn * 10.01, z_fl_bot + 0.01 - 0.0)]).close().extrude(ry1 - ry0 + 2))
        wedge_cut = w if wedge_cut is None else wedge_cut.union(w)
    flange = flange.cut(wedge_cut)
    part = bridge.union(rib).union(flange)
    part = part.cut(cq.Workplane("XY").workplane(offset=z_fl_bot - ch - 1)
                    .pushPoints(HEAD_SCREWS).circle(PI_PILOT / 2).extrude(ch + flange_t + 2))
    return part


def kamera_kopf():
    """Head plate: camera standoffs, LED-ring posts (v9: radar moved to its own holder).
    Printed with the plate on the bed (as installed), no supports."""
    import math
    _, z_cam_pcb, z_head_top, z_head_bot = _z_levels()
    hy0, hy1 = -24.0, 22.0        # v9: shorter, no radar holder on top any more
    head = (cq.Workplane("XY").workplane(offset=z_head_bot)
            .center(0, (hy0 + hy1) / 2).rect(54, hy1 - hy0).extrude(HEAD_T))
    # open notch at the lower edge for the camera's flat cable (v2): the cable leaves the
    # connector straight down in the plane of the board, passes the board edge and can then
    # bend backwards in free space. (v1 had a closed window right behind the connector -
    # the cable would have needed a hairpin bend in 3 mm, which does not work.)
    y_cam_bottom = -(CAM_H - CAM_LENS_FROM_TOP)          # lower edge of the camera board
    y0, y1 = y_cam_bottom - 1.0, hy0 - 5.0               # from just below the board to past the edge
    head = head.cut(cq.Workplane("XY").workplane(offset=z_head_bot - 1)
                    .center(0, (y0 + y1) / 2).rect(KABEL_SCHLITZ_B, y0 - y1).extrude(HEAD_T + 2))
    # screw holes to the base (heads end up under the camera board)
    head = head.cut(cq.Workplane("XY").workplane(offset=z_head_bot - 1)
                    .pushPoints(HEAD_SCREWS).circle(HEAD_SCREW_CLEAR / 2).extrude(HEAD_T + 2))
    # camera standoffs
    so = None
    for (x, y) in CAM_HOLES:
        c = (cq.Workplane("XY").workplane(offset=z_head_top)
             .center(x, y).circle(2.2).extrude(CAM_STANDOFF))   # v6: 2.2 (head screws next to it)
        so = c if so is None else so.union(c)
    so = so.cut(cq.Workplane("XY").workplane(offset=z_head_top - 2)
                .pushPoints(CAM_HOLES).circle(CAM_PILOT / 2).extrude(CAM_STANDOFF + 3))
    # LED-ring supports (v10): wide pads (whole ring width x 7 mm) for double-sided tape plus a
    # small lip on the outside that centres the ring and stops it from sliding.
    posts = None
    z_ring_bot = Z_RING_TOP - RING_THK
    r_in, r_out = RING_ID / 2 + 0.3, RING_OD / 2 - 0.3
    for a in RING_POST_ANGLES:
        p = (cq.Workplane("XY").workplane(offset=z_head_top)
             .center((r_in + r_out) / 2, 0).rect(r_out - r_in, 7).extrude(z_ring_bot - z_head_top))
        lip = (cq.Workplane("XY").workplane(offset=z_head_top)
               .center(RING_OD / 2 + FIT + 0.8, 0).rect(1.6, 7).extrude(z_ring_bot - z_head_top + RING_LIP))
        p = p.union(lip).rotate((0, 0, 0), (0, 0, 1), a)
        posts = p if posts is None else posts.union(p)
    part = head.union(so).union(posts)
    return part


def pi_platte():
    """Plate for the Pi Zero 2 WH (v5: Pi crosswise, camera socket towards the camera).
    Upper part carries the Pi, a tongue reaches down to the old PCB bosses (original screws)."""
    t = 2.0       # plate thickness at the screws (original 1.7 x 5 screws!)
    rib_h = 3.0   # stiffening ribs on top
    px, py = PI_CENTER
    # upper field under the Pi (+/- 1 mm around the board) and tongue down to the bosses
    up_w, up_h = PI_L + 2, PI_W + 4
    bx0, bx1 = PCB_SCREW_BOSSES[0][0] - 36, PCB_SCREW_BOSSES[0][0] + 6        # 70.3 .. 112.3
    by0, by1 = PCB_SCREW_BOSSES[1][1] - 5, py                                  # -72.5 .. centre
    def body(z, h, shrink=0.0):
        a = (cq.Workplane("XY").workplane(offset=z).center(px, py)
             .rect(up_w - 2 * shrink, up_h - 2 * shrink).extrude(h))
        b = (cq.Workplane("XY").workplane(offset=z).center((bx0 + bx1) / 2, (by0 + by1) / 2)
             .rect(bx1 - bx0 - 2 * shrink, by1 - by0 - 2 * shrink).extrude(h))
        return a.union(b)
    plate = body(Z_PCB_BOSS_TOP, t)
    frame = body(Z_PCB_BOSS_TOP + t, rib_h).cut(body(Z_PCB_BOSS_TOP + t - 1, rib_h + 2, shrink=3.0))
    plate = plate.union(frame)
    # screw holes + head clearance
    for (x, y) in PCB_SCREW_BOSSES:
        plate = plate.cut(cq.Workplane("XY").workplane(offset=Z_PCB_BOSS_TOP - 1)
                          .center(x, y).circle(PCB_SCREW_HOLE / 2).extrude(t + 2))
        plate = plate.cut(cq.Workplane("XY").workplane(offset=Z_PCB_BOSS_TOP + t)
                          .center(x, y).circle(3.2).extrude(rib_h + 1))
    for (x, y) in PCB_PIN_BOSSES:   # locating pins pass through -> plate cannot shift
        plate = plate.cut(cq.Workplane("XY").workplane(offset=Z_PCB_BOSS_TOP - 1)
                          .center(x + 1.0, y).rect(*PIN_CLEAR).extrude(t + rib_h + 2))
    # Pi standoffs (Pi long side along X)
    holes = [(px + sx * PI_HOLE_DX / 2, py + sy * PI_HOLE_DY / 2) for sx in (-1, 1) for sy in (-1, 1)]
    for (x, y) in holes:
        plate = plate.union(cq.Workplane("XY").workplane(offset=Z_PCB_BOSS_TOP + t)
                            .center(x, y).circle(3.0).extrude(PI_STANDOFF))
    plate = plate.cut(cq.Workplane("XY").workplane(offset=Z_PCB_BOSS_TOP + 0.6)
                      .pushPoints(holes).circle(PI_PILOT / 2).extrude(t + PI_STANDOFF + 1))
    # cable-tie slots (-Y side). Since v11 the power socket is on the +Y side; the slots stay
    # (plate already printed) and can hold the GPIO wires instead.
    plate = plate.cut(cq.Workplane("XY").workplane(offset=Z_PCB_BOSS_TOP - 1)
                      .pushPoints([(px + PI_PWR_X - 5, py - up_h / 2 + 3), (px + PI_PWR_X + 5, py - up_h / 2 + 3)])
                      .rect(2.5, 4).extrude(t + rib_h + 2))
    return plate


def radar_halter():
    """v9: stand-alone radar holder beside the camera, on the back-wall floor (fixed with
    strong double-sided tape). U-shaped tower, open towards the Pi (-Y): the 5 Dupont plugs
    point backwards into the tower and the wires leave sideways - nothing to thread through.
    The radar lies in a 2 mm pocket at the top (secure with a small piece of tape)."""
    rx, ry = RADAR_CENTER
    z_back = Z_RADAR_FRONT - RADAR_PCB
    z_top = Z_RADAR_FRONT + 1.0                  # 1 mm rim above the radar front
    ow, oh = RADAR_W + 2 * FIT + 4, RADAR_H + 2 * FIT + 4
    base = (cq.Workplane("XY").workplane(offset=Z_RADAR_FLOOR).center(rx, ry)
            .rect(ow + 8, oh + 8).extrude(2.0))
    tube = (cq.Workplane("XY").workplane(offset=Z_RADAR_FLOOR + 2.0).center(rx, ry)
            .rect(ow, oh).extrude(z_top - Z_RADAR_FLOOR - 2.0))
    tube = tube.cut(cq.Workplane("XY").workplane(offset=Z_RADAR_FLOOR + 2.0).center(rx, ry)
                    .rect(RADAR_W - 3, RADAR_H - 3).extrude(60))
    tube = tube.cut(cq.Workplane("XY").workplane(offset=z_back).center(rx, ry)
                    .rect(RADAR_W + 2 * FIT, RADAR_H + 2 * FIT).extrude(10))
    # open side towards the Pi (header edge of the radar), full height above the base
    y_open1 = ry - RADAR_H / 2 + PLUG_ZONE
    open_side = (cq.Workplane("XY").workplane(offset=Z_RADAR_FLOOR + 2.0)
                 .center(rx, (ry - oh / 2 - 1 + y_open1) / 2)
                 .rect(RADAR_W + 2 * FIT, y_open1 - (ry - oh / 2 - 1)).extrude(60))
    return base.union(tube).cut(open_side)


TESTTEIL_VERSION = 2


def testteil():
    """Quick fit test (~15 min): camera + Pi hole patterns, screw holes, pin window, radar pocket.
    v2: features no longer overlap (v1 cut into a camera standoff and put a Pi standoff
    into the radar pocket)."""
    W, H = 90.0, 45.0
    base = cq.Workplane("XY").rect(W, H).extrude(2)
    # camera standoffs (21 x 12.5), same as on kamera_kopf
    cam = [(x - 28, y - 3.5) for (x, y) in CAM_HOLES]
    base = base.union(cq.Workplane("XY").workplane(offset=2).pushPoints(cam).circle(2.4).extrude(CAM_STANDOFF))
    base = base.cut(cq.Workplane("XY").workplane(offset=0.6).pushPoints(cam)
                    .circle(CAM_PILOT / 2).extrude(6))
    # two Pi standoffs (23 mm = short side of the Pi hole pattern), same as on pi_platte
    pi = [(0, -9.5), (0, 13.5)]
    base = base.union(cq.Workplane("XY").workplane(offset=2).pushPoints(pi).circle(3).extrude(PI_STANDOFF))
    base = base.cut(cq.Workplane("XY").workplane(offset=0.6).pushPoints(pi)
                    .circle(PI_PILOT / 2).extrude(7))
    # clearance holes: original speaker screw (M2.6), original PCB screw (1.7), pin window
    base = base.cut(cq.Workplane("XY").pushPoints([(-38, -16)]).circle(SPK_SCREW_HOLE / 2).extrude(5))
    base = base.cut(cq.Workplane("XY").pushPoints([(-30, -16)]).circle(PCB_SCREW_HOLE / 2).extrude(5))
    base = base.cut(cq.Workplane("XY").center(-18, -16).rect(*PIN_CLEAR).extrude(5))
    # radar pocket, same as on kamera_kopf
    rp = (26, -3)
    base = base.union(cq.Workplane("XY").workplane(offset=2).center(*rp)
                      .rect(RADAR_W + 2 * FIT + 4, RADAR_H + 2 * FIT + 4).extrude(2)
                      .cut(cq.Workplane("XY").workplane(offset=1).center(*rp)
                           .rect(RADAR_W + 2 * FIT, RADAR_H + 2 * FIT).extrude(5)))
    base = base.cut(cq.Workplane("XY").workplane(offset=-1).center(*rp)
                    .rect(RADAR_W - 3, RADAR_H - 3).extrude(5))
    # engraved labels (0.6 mm deep) so nobody has to guess what is what
    labels = [("KAMERA", (-28, 18)), ("PI", (7, 19)), ("RADAR", (26, 14)), ("A", (-38, -21.2)),
              ("B", (-30, -21.2)), ("C", (-18, -21.2)), ("v2", (40, -19))]
    for txt, (x, y) in labels:
        try:
            t = (cq.Workplane("XY").workplane(offset=2 - 0.6).center(x, y)
                 .text(txt, 3.2, 0.7, kind="bold", halign="center", valign="center"))
            base = base.cut(t)
        except Exception:                      # noqa: BLE001 - no font available: skip labels
            break
    return base


def zentrier_schablone():
    """Thin template 226 x 226 mm laid into the frame pocket: marks the exact centre
    (camera window) on the front/fabric and helps positioning the acrylic plate."""
    s = 226.4 - 2 * FIT
    t = 0.8
    outer = cq.Workplane("XY").rect(s, s).extrude(t)
    outer = outer.cut(cq.Workplane("XY").rect(s - 20, s - 20).extrude(t + 1))
    arms = (cq.Workplane("XY").rect(s - 2, 12).extrude(t)
            .union(cq.Workplane("XY").rect(12, s - 2).extrude(t)))
    hub = cq.Workplane("XY").circle(16).extrude(t)
    part = outer.union(arms).union(hub)
    part = part.cut(cq.Workplane("XY").circle(14.0 / 2).extrude(t + 1))   # hole to cut in fabric
    part = part.cut(cq.Workplane("XY").center(*RADAR_CENTER).rect(6, 6).extrude(t + 1))  # radar mark
    # "OBEN" marker notch on the top arm
    part = part.cut(cq.Workplane("XY").center(0, s / 2 - 5).polygon(3, 8).extrude(t + 1))
    return part


# ---------------------------------------------------------------- export
def _to_print(wp, flip=False):
    """Move part so its lowest face is on z=0 (optionally flipped upside down)."""
    shape = wp.val()
    if flip:
        shape = shape.rotate((0, 0, 0), (1, 0, 0), 180)
    bb = shape.BoundingBox()
    return shape.translate((-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin))


PARTS = {
    # name: (builder, positioned_in_frame, flip_for_print)
    "kamera_sockel": (kamera_sockel, True, False),
    "kamera_kopf": (kamera_kopf, True, False),
    "pi_platte": (pi_platte, True, False),
    "radar_halter": (radar_halter, True, False),
    "testteil": (testteil, False, False),
    "zentrier_schablone": (zentrier_schablone, False, False),
}

if __name__ == "__main__":
    (OUT / "baugruppe").mkdir(parents=True, exist_ok=True)
    for name, (fn, positioned, flip) in PARTS.items():
        wp = fn()
        if positioned:
            cq.exporters.export(wp, str(OUT / "baugruppe" / f"{name}_eingebaut.step"))
        pr = _to_print(wp, flip)
        cq.exporters.export(pr, str(OUT / f"{name}.stl"), tolerance=0.02, angularTolerance=0.1)
        cq.exporters.export(pr, str(OUT / f"{name}.step"))
        bb = pr.BoundingBox()
        print(f"{name:20s} {bb.xlen:6.1f} x {bb.ylen:6.1f} x {bb.zlen:5.1f} mm  vol {pr.Volume()/1000:5.1f} cm3")


def export_3mf():
    """Two build plates for Bambu Studio (256 x 256 mm): parts already arranged."""
    plate1 = [("kamera_sockel", (-90, -40)), ("kamera_kopf", (-30, -40)),
              ("pi_platte", (40, -40)), ("testteil", (10, 60)),
              ("radar_halter", (85, 40))]
    shapes = []
    for name, (x, y) in plate1:
        fn = PARTS[name][0]
        shapes.append(_to_print(fn(), PARTS[name][2]).translate((x + 128, y + 128, 0)))
    cq.exporters.export(cq.Compound.makeCompound(shapes), str(OUT / "druckplatte_1_halterungen.3mf"))
    s = _to_print(zentrier_schablone()).translate((128, 128, 0))
    cq.exporters.export(s, str(OUT / "druckplatte_2_schablone.3mf"))


if __name__ == "__main__":
    export_3mf()
    print("3MF ok")
