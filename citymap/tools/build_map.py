"""OSM-Kacheln -> kompakte JSON-Karte (mm-Koordinaten) fuer den City-Frame-Konfigurator.

Beispiel:
  python3 build_map.py osm/ ../hamburg_detail.json --center 53.5450 9.9815 --scale 4000 --exag 1.0
  python3 build_map.py osm/ ../hamburg_uebersicht.json --center 53.55215 9.9760 --scale 12500 --exag 2.0

Druckbarkeit: Alles, was schmaler als --minfeat (Standard 0,8 mm = 2 Bahnen einer 0,4-mm-Duese) ist,
wird entfernt; Haeuser, die aneinander stossen, bleiben als Block erhalten.
"""
import argparse, glob, json, math, xml.etree.ElementTree as ET
from shapely.geometry import LineString, Polygon, box
from shapely.ops import polygonize, unary_union, linemerge
from shapely.strtree import STRtree

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--center", nargs=2, type=float, required=True, metavar=("LAT", "LON"))
ap.add_argument("--scale", type=float, required=True, help="Massstab 1:N")
ap.add_argument("--plate", type=float, default=226.4, help="Kartenflaeche in mm (Bildflaeche Fantastic Frame)")
ap.add_argument("--exag", type=float, default=1.0, help="Hoehen-Ueberhoehung")
ap.add_argument("--minfeat", type=float, default=0.8, help="kleinste druckbare Breite in mm")
ap.add_argument("--tiles", nargs=4, type=float, default=[53.5365, 9.9510, 53.5665, 10.0015],
                metavar=("LAT0", "LON0", "LAT1", "LON1"), help="Gebiet, das die OSM-Kacheln komplett abdecken")
ap.add_argument("--minh", type=float, default=0.8, help="kleinste Gebaeudehoehe in mm")
A = ap.parse_args()

LAT0, LON0 = A.center
F = 1000.0 / A.scale                 # mm pro Meter
SIZE = A.plate
KX = 111320 * math.cos(math.radians(LAT0)) * F
KY = 111195 * F

def proj(lon, lat):
    return ((lon - LON0) * KX, (lat - LAT0) * KY)

nodes, ways, rels = {}, {}, {}
for f in sorted(glob.glob(A.src + "/*.osm")):
    for ev, el in ET.iterparse(f):
        if el.tag == "node":
            nodes[el.get("id")] = (float(el.get("lon")), float(el.get("lat")))
        elif el.tag == "way":
            ways[el.get("id")] = ([n.get("ref") for n in el.findall("nd")],
                                  {t.get("k"): t.get("v") for t in el.findall("tag")})
        elif el.tag == "relation":
            rels[el.get("id")] = ([(m.get("type"), m.get("ref"), m.get("role")) for m in el.findall("member")],
                                  {t.get("k"): t.get("v") for t in el.findall("tag")})
        if el.tag in ("node", "way", "relation"):
            el.clear()

def coords(wid):
    refs = ways[wid][0]
    pts = [proj(*nodes[r]) for r in refs if r in nodes]
    return pts if len(pts) == len(refs) else None

BBOX = box(-SIZE / 2, -SIZE / 2, SIZE / 2, SIZE / 2)
r2 = lambda v: round(v, 2)
MINA = A.minfeat ** 2

def ring_out(poly, tol, mina=MINA):
    poly = poly.simplify(tol, preserve_topology=True)
    out = []
    for p in getattr(poly, "geoms", [poly]):
        if p.is_empty or p.geom_type != "Polygon" or p.area < mina:
            continue
        out.append([[r2(c) for xy in p.exterior.coords[:-1] for c in xy]] +
                   [[r2(c) for xy in h.coords[:-1] for c in xy] for h in p.interiors if Polygon(h).area > mina])
    return out

# ---------- Wahrzeichen (echte Positionen) ----------
LM = {"elphi": (9.98418, 53.54133), "michel": (9.97880, 53.54839),
      "tower": (9.97611, 53.56300), "millerntor": (9.96781, 53.55456),
      "volkspark": (9.89869, 53.58718), "dom": (9.97057, 53.55415), "tanzend": (9.96819, 53.54962)}
LMR = {"elphi": 85, "michel": 50, "tower": 35, "millerntor": 125, "volkspark": 110, "dom": 150, "tanzend": 30}  # Meter: hier ersetzt das Modell die OSM-Gebaeude
lm_xy = {k: proj(*v) for k, v in LM.items()}

# ---------- Gebaeude ----------
def height_m(tags):
    try:
        if "height" in tags:
            return float(tags["height"].split()[0].replace(",", "."))
        if "building:levels" in tags:
            return float(tags["building:levels"]) * 3.2 + 1.5
    except ValueError:
        pass
    return 13.0

bpolys = []  # (poly_mm, h_m)
for wid, (refs, tags) in ways.items():
    if "building" in tags and refs and refs[0] == refs[-1]:
        c = coords(wid)
        if c and len(c) >= 4:
            bpolys.append((Polygon(c).buffer(0), height_m(tags)))
for rid, (mem, tags) in rels.items():
    if "building" in tags and tags.get("type") == "multipolygon":
        outer = [coords(r) for t, r, role in mem if t == "way" and role == "outer" and r in ways]
        for p in polygonize([LineString(c) for c in outer if c]):
            bpolys.append((p, height_m(tags)))

def lm_of(p):
    c = p.centroid
    return next((k for k, (x, y) in lm_xy.items() if math.hypot(c.x - x, c.y - y) < LMR[k] * F), None)

# Druckbarkeit: Oeffnung (erst schrumpfen, dann wachsen) auf der Vereinigung aller Gebaeude
clip = [(p.intersection(BBOX), h) for p, h in bpolys if p.intersects(BBOX)]
clip = [(p, h) for p, h in clip if not p.is_empty]
union = unary_union([p for p, h in clip])
r = A.minfeat / 2
printable = union.buffer(-r, join_style=2).buffer(r, join_style=2)
buildings, removed, rm = [], 0, []
for p, h in clip:
    piece = p.intersection(printable)
    rings = ring_out(piece, 0.08) if not piece.is_empty else []
    if not rings:
        removed += 1
        rm += ring_out(p, 0.08, 0.0)
        continue
    hmm = max(A.minh, min(h, 90) * F * A.exag)
    lm = lm_of(p)
    for rg in rings:
        b = {"h": round(hmm, 2), "r": rg}
        if lm:
            b["lm"] = lm
        buildings.append(b)

# ---------- Wasser ----------
def is_water(tags):
    return (tags.get("natural") in ("water", "coastline") or tags.get("waterway") in ("riverbank", "dock")
            or tags.get("landuse") in ("basin", "reservoir"))

wlines = []
for wid, (refs, tags) in ways.items():
    if is_water(tags):
        c = coords(wid)
        if c and len(c) > 1:
            wlines.append(LineString(c))
for rid, (mem, tags) in rels.items():
    if is_water(tags):
        for t, rr, role in mem:
            if t == "way" and rr in ways and role in ("outer", "inner", ""):
                c = coords(rr)
                if c and len(c) > 1:
                    wlines.append(LineString(c))
# Wasserflaechen auf dem ganzen geladenen Gebiet bestimmen (sonst kippt die Erkennung bei kleinen Ausschnitten)
(dx0, dy0), (dx1, dy1) = proj(A.tiles[1], A.tiles[0]), proj(A.tiles[3], A.tiles[2])
DATA = box(dx0, dy0, dx1, dy1)
merged = unary_union([l.intersection(DATA) for l in wlines] + [DATA.exterior])
tree = STRtree([p.representative_point() for p, h in bpolys])
water = []
for f in polygonize(merged):
    area_m2 = f.area / F ** 2
    if area_m2 < 400:
        continue
    if len(tree.query(f, predicate="contains")) / area_m2 < 7.8e-5:  # kaum Gebaeude -> Wasser
        water.append(f)
water_u = unary_union(water).intersection(BBOX)
water_out = ring_out(water_u, 0.1)

# ---------- Parks ----------
def is_park(tags):
    return (tags.get("leisure") in ("park", "garden", "pitch", "playground") or tags.get("landuse") in ("grass", "cemetery", "recreation_ground", "village_green", "forest")
            or tags.get("natural") == "wood")
pp = []
for wid, (refs, tags) in ways.items():
    if is_park(tags) and refs and refs[0] == refs[-1]:
        c = coords(wid)
        if c and len(c) >= 4:
            pp.append(Polygon(c).buffer(0))
for rid, (mem, tags) in rels.items():
    if is_park(tags):
        ls = [LineString(coords(x)) for t, x, role in mem if t == "way" and role == "outer" and x in ways and coords(x)]
        pp += list(polygonize(linemerge(ls) if ls else []))
park_u = unary_union([p for p in pp if p.is_valid]).intersection(BBOX).difference(water_u)
parks_out = ring_out(park_u, 0.15)

# ---------- Strassen / Bahn (nur Farbe, Breite in Metern) ----------
W = {"motorway": 26, "trunk": 24, "primary": 20, "secondary": 16, "tertiary": 13,
     "residential": 9, "unclassified": 9, "living_street": 7, "pedestrian": 7, "rail": 6}
roads = {}
for wid, (refs, tags) in ways.items():
    k = tags.get("highway") or ("rail" if tags.get("railway") == "rail" else None)
    if k not in W:
        continue
    c = coords(wid)
    if not c or len(c) < 2:
        continue
    g = LineString(c).intersection(BBOX)
    for l in getattr(g, "geoms", [g]):
        if l.is_empty or l.geom_type != "LineString" or l.length < 0.3:
            continue
        roads.setdefault(k, []).append([r2(v) for xy in l.simplify(0.1).coords for v in xy])

# ---------- Stadionflächen und Spielfelder ----------
spolys, pitch, fpolys = [], [], []
for wid, (refs, tags) in ways.items():
    if refs and refs[0] == refs[-1] and tags.get("landuse") == "fairground" and coords(wid):
        fpolys.append(Polygon(coords(wid)).buffer(0))  # Dom-Gelaende (Heiligengeistfeld)
    if refs and refs[0] == refs[-1] and tags.get("leisure") in ("stadium", "pitch"):
        c = coords(wid)
        if not c or len(c) < 4:
            continue
        p = Polygon(c).buffer(0)
        if tags["leisure"] == "stadium":
            spolys.append(p)
        elif any(math.hypot(p.centroid.x - x, p.centroid.y - y) < 40 * F for x, y in lm_xy.values()):
            pitch.append(p)  # Spielfeld im Stadion eines Wahrzeichens
pitch_out = ring_out(unary_union(pitch).intersection(BBOX), 0.05) if pitch else []

# ---------- Grundrisse der Wahrzeichen ----------
lmfoot = {}
for k, (x, y) in lm_xy.items():
    near = lambda ps: [p for p in ps if math.hypot(p.centroid.x - x, p.centroid.y - y) < LMR[k] * F]
    cands = near(fpolys) if k == "dom" else near([p for p, h in bpolys])
    if not cands:  # Stadion ohne Gebäude-Umriss in OSM: Stadionfläche nehmen
        cands = near(spolys)
    if not cands:
        continue
    big = max(cands, key=lambda p: p.area)
    mrr = list(big.minimum_rotated_rectangle.exterior.coords)
    e = max([(mrr[i], mrr[i + 1]) for i in range(4)], key=lambda ab: math.dist(*ab))
    ang = math.degrees(math.atan2(e[1][1] - e[0][1], e[1][0] - e[0][0])) % 180
    c = big.centroid
    # Grundriss in Metern relativ zum Schwerpunkt (massstabsunabhaengig)
    lmfoot[k] = {"c": [r2(c.x), r2(c.y)], "a": round(ang, 1),
                 "r_m": [round(v / F, 1) for xy in big.simplify(0.4 * F).exterior.coords[:-1] for v in (xy[0] - c.x, xy[1] - c.y)]}

half = SIZE / 2
out = {
    "plate": SIZE, "scale": A.scale, "mm_per_m": F, "exag": A.exag, "size_m": round(SIZE / F),
    "center": [LAT0, LON0], "minfeat": A.minfeat,
    "inside": {k: abs(x) < half - 3 and abs(y) < half - 3 for k, (x, y) in lm_xy.items()},
    "landmarks": {k: [r2(x), r2(y)] for k, (x, y) in lm_xy.items()},
    "lmfoot": lmfoot, "water": water_out, "parks": parks_out, "pitch": pitch_out,
    "roads": [{"k": k, "w": W[k], "l": v} for k, v in roads.items()],
    "buildings": buildings, "removed": rm,
    "stats": {"osm": len(clip), "removed": removed, "maxh": max([b["h"] for b in buildings if not b.get("lm")] or [0])},
}
json.dump(out, open(A.out, "w"), separators=(",", ":"))
print(f"1:{A.scale:.0f}  {out['size_m']} m  Gebaeude {len(clip)} -> {len(buildings)} Teile, {removed} zu klein entfernt, "
      f"max. Hoehe {out['stats']['maxh']} mm, innen: {out['inside']}")
