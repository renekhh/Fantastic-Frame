"""Karte (JSON von build_map.py) -> druckfertige STL (ein geschlossener Koerper).

Aufbau: Sockelplatte, Wasser als Vertiefung, Gebaeude als Prismen, optional der Michel als Modell.
Alle Teile sind mindestens --minfeat breit (Standard 0,8 mm = zwei Bahnen einer 0,4-mm-Duese).

  python3 build_stl.py karte.json teststueck.stl --base 2.0 --water 0.8 --michel 1.0
"""
import argparse, json, math
import numpy as np
import manifold3d as mf
import trimesh

ap = argparse.ArgumentParser()
ap.add_argument("map"); ap.add_argument("out")
ap.add_argument("--base", type=float, default=2.0, help="Sockelstaerke mm")
ap.add_argument("--water", type=float, default=0.8, help="Wasser-Vertiefung mm")
ap.add_argument("--michel", type=float, default=0.0, help="Michel-Modell einsetzen (Groesse, 0 = aus)")
ap.add_argument("--minfeat", type=float, default=0.8)
A = ap.parse_args()
M = json.load(open(A.map))
P, B = M["plate"], A.base
OK = mf.Manifold

def cs(rings):
    """Ringe [aussen, loecher...] (flache Listen) -> CrossSection."""
    polys = []
    for i, r in enumerate(rings):
        a = np.array(r, dtype=float).reshape(-1, 2)
        area = 0.5 * np.sum(a[:, 0] * np.roll(a[:, 1], -1) - np.roll(a[:, 0], -1) * a[:, 1])
        if (area > 0) != (i == 0):   # aussen gegen, Loecher mit dem Uhrzeigersinn
            a = a[::-1]
        polys.append(a)
    return mf.CrossSection(polys)

def union(parts):
    parts = [p for p in parts if not p.is_empty()]
    return mf.Manifold.batch_boolean(parts, mf.OpType.Add) if parts else OK()

# ---------- Sockel mit Wasser-Vertiefung ----------
base = OK.cube([P, P, B]).translate([-P / 2, -P / 2, 0])
water = [cs(w).offset(0.02, mf.JoinType.Miter) for w in M["water"]]
if water and A.water > 0:
    wcut = union([w.extrude(A.water + 0.5).translate([0, 0, B - A.water]) for w in water])
    base = base - wcut

# ---------- Gebaeude ----------
use_michel = A.michel > 0 and "michel" in M["lmfoot"]
blds = []
for b in M["buildings"]:
    if use_michel and b.get("lm") == "michel":
        continue
    blds.append(cs(b["r"]).offset(0.02, mf.JoinType.Miter).extrude(b["h"] + 0.01).translate([0, 0, B - 0.01]))
city = union(blds)
# Gebaeude, die ueber Wasser ragen (Pontons, Schiffe), bekommen ihren Sockel zurueck
solid = union([base, city])

# ---------- Michel (vereinfacht, gleiche Masse wie im Konfigurator) ----------
def michel(s):
    F = M["mm_per_m"] * s
    H = F * M["exag"]
    w = lambda m: max(m * F, A.minfeat)        # Breite nie unter Mindestmass
    def box(x, y, z, cx=0, cz=0):              # x = Laenge, y = Hoehe (m), z = Breite; Fuss auf z0
        return OK.cube([w(x), w(z), y * H]).translate([cx - w(x) / 2, -w(z) / 2, cz])
    def cyl(r0, r1, h, z0, cx=0, cy=0, n=24):
        return OK.cylinder(h * H, max(r0 * F, A.minfeat / 2), max(r1 * F, A.minfeat / 2), n).translate([cx, cy, z0 * H])
    def gable(L, W, h, rh, cx):
        body = box(L, h, W, cx)
        tri = mf.CrossSection([np.array([[-W / 2 * F, 0], [W / 2 * F, 0], [0, rh * H]])])
        roof = tri.extrude(L * F).rotate([90, 0, 90]).translate([cx - L * F / 2, 0, h * H])
        return body + roof
    tx = 26 * F
    parts = [gable(56, 34, 26, 16, -6 * F),
             gable(30, 52, 26, 16, 0).rotate([0, 0, 90]).translate([-4 * F, 0, 0]),
             box(20, 72, 20, tx), box(16, 12, 16, tx, 72 * H),
             cyl(7.2, 7.2, 14, 84, tx), cyl(9, 6.5, 4, 98, tx), cyl(5, 5, 8, 102, tx),
             cyl(5.4, 0.3, 22, 110, tx), OK.sphere(max(1.6 * F, A.minfeat / 2), 16).translate([tx, 0, 132 * H])]
    for i in range(8):
        a = i / 8 * 2 * math.pi
        parts.append(cyl(0.9, 0.9, 12, 84, tx + math.cos(a) * 8.2 * F, math.sin(a) * 8.2 * F, 8))
    m = union(parts)
    f = M["lmfoot"]["michel"]
    return m.rotate([0, 0, f["a"]]).translate([f["c"][0], f["c"][1], B - 0.01])

if use_michel:
    solid = solid + michel(A.michel)

solid = solid ^ OK.cube([P, P, 200]).translate([-P / 2, -P / 2, 0])   # sauber auf die Platte zuschneiden
mesh = solid.to_mesh()
tm = trimesh.Trimesh(vertices=mesh.vert_properties[:, :3], faces=mesh.tri_verts, process=True)
tm.merge_vertices()
tm.export(A.out)
bb = tm.bounds
print(f"{A.out}: {bb[1][0]-bb[0][0]:.1f} x {bb[1][1]-bb[0][1]:.1f} x {bb[1][2]:.1f} mm, "
      f"{len(tm.faces)} Dreiecke, wasserdicht={tm.is_watertight}, Volumen {tm.volume/1000:.1f} cm3")
