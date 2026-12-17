"""OSM tiles -> kompakte JSON-Karte (mm-Koordinaten) fuer den City-Frame-Konfigurator."""
import glob, json, math, sys, xml.etree.ElementTree as ET
from shapely.geometry import LineString, Polygon, Point, box
from shapely.ops import polygonize, unary_union, linemerge

SRC, OUT = sys.argv[1], sys.argv[2]
LON0, LON1, LAT0, LAT1 = 9.9510, 10.0015, 53.5365, 53.5665
SIZE = 240.0  # mm Kartenflaeche

def proj(lon, lat):
    return ((lon - LON0) / (LON1 - LON0) * SIZE - SIZE / 2,
            (lat - LAT0) / (LAT1 - LAT0) * SIZE - SIZE / 2)

MM_PER_M = SIZE / ((LAT1 - LAT0) * 111195)
nodes, ways, rels = {}, {}, {}
for f in sorted(glob.glob(SRC + "/*.osm")):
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
print("nodes", len(nodes), "ways", len(ways), "rels", len(rels))

def coords(wid):
    refs = ways[wid][0]
    pts = [proj(*nodes[r]) for r in refs if r in nodes]
    return pts if len(pts) == len(refs) else None

BBOX = box(-SIZE / 2, -SIZE / 2, SIZE / 2, SIZE / 2)
r1 = lambda v: round(v, 1)

def ring_out(poly, tol):
    poly = poly.simplify(tol, preserve_topology=True)
    out = []
    for p in getattr(poly, "geoms", [poly]):
        if p.is_empty or p.area < 0.4:
            continue
        out.append([[r1(c) for xy in p.exterior.coords[:-1] for c in xy]] +
                   [[r1(c) for xy in h.coords[:-1] for c in xy] for h in p.interiors if Polygon(h).area > 0.4])
    return out

# ---------- Wahrzeichen (echte Positionen) ----------
LM = {
    "elphi": (9.98418, 53.54133), "michel": (9.97880, 53.54839),
    "tower": (9.97611, 53.56300), "millerntor": (9.96781, 53.55456),
}
LMR = {"elphi": 6, "michel": 3.5, "tower": 2.5, "millerntor": 9}  # mm Radius, in dem Gebaeude ersetzt werden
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

bpolys = []  # (poly, h_m)
for wid, (refs, tags) in ways.items():
    if "building" in tags and refs and refs[0] == refs[-1]:
        c = coords(wid)
        if c and len(c) >= 4:
            p = Polygon(c)
            if p.is_valid and p.intersects(BBOX):
                bpolys.append((p, height_m(tags)))
for rid, (mem, tags) in rels.items():
    if "building" in tags and tags.get("type") == "multipolygon":
        outer = [coords(r) for t, r, role in mem if t == "way" and role == "outer" and r in ways]
        lines = [LineString(c) for c in outer if c]
        for p in polygonize(lines):
            if p.intersects(BBOX):
                bpolys.append((p, height_m(tags)))

buildings = []
for p, h in bpolys:
    p = p.intersection(BBOX)
    if p.is_empty or p.area < 0.5:
        continue
    c = p.centroid
    lm = next((k for k, (x, y) in lm_xy.items() if math.hypot(c.x - x, c.y - y) < LMR[k]), None)
    hmm = max(0.6, min(h, 60) * MM_PER_M * 2.2)  # 2,2-fach ueberhoeht
    for rings in ring_out(p, 0.12):
        b = {"h": round(hmm, 2), "r": rings}
        if lm:
            b["lm"] = lm
        buildings.append(b)

# ---------- Wasser ----------
def is_water(tags):
    return (tags.get("natural") == "water" or tags.get("waterway") in ("riverbank", "dock")
            or tags.get("landuse") in ("basin", "reservoir") or tags.get("natural") == "coastline")

wlines = []
for wid, (refs, tags) in ways.items():
    if is_water(tags):
        c = coords(wid)
        if c and len(c) > 1:
            wlines.append(LineString(c))
for rid, (mem, tags) in rels.items():
    if is_water(tags):
        for t, r, role in mem:
            if t == "way" and r in ways and role in ("outer", "inner", ""):
                c = coords(r)
                if c and len(c) > 1:
                    wlines.append(LineString(c))
merged = unary_union([l.intersection(BBOX.buffer(0.01)) for l in wlines] + [BBOX.exterior])
faces = list(polygonize(merged))
bcent = [p.representative_point() for p, h in bpolys]
from shapely.strtree import STRtree
tree = STRtree(bcent)
water = []
for f in faces:
    if f.area < 1:
        continue
    n = len(tree.query(f, predicate="contains"))
    dens = n / f.area
    if dens < 0.015:
        water.append(f)
print("faces", len(faces), "water faces", len(water))
water_u = unary_union(water)
water_out = ring_out(water_u, 0.15)

# ---------- Parks ----------
plines = []
def is_park(tags):
    return tags.get("leisure") in ("park", "garden") or tags.get("landuse") in ("grass", "cemetery", "recreation_ground", "village_green")
pp = []
for wid, (refs, tags) in ways.items():
    if is_park(tags) and refs and refs[0] == refs[-1]:
        c = coords(wid)
        if c and len(c) >= 4:
            pp.append(Polygon(c).buffer(0))
for rid, (mem, tags) in rels.items():
    if is_park(tags):
        ls = [LineString(coords(r)) for t, r, role in mem if t == "way" and role == "outer" and r in ways and coords(r)]
        pp += list(polygonize(linemerge(ls) if ls else []))
park_u = unary_union([p for p in pp if p.is_valid]).intersection(BBOX).difference(water_u)
parks_out = ring_out(park_u, 0.2)

# ---------- Strassen / Bahn ----------
W = {"motorway": 1.6, "trunk": 1.5, "primary": 1.3, "secondary": 1.1, "tertiary": 0.9,
     "residential": 0.55, "unclassified": 0.55, "living_street": 0.45, "pedestrian": 0.45, "rail": 0.35}
roads = {}
for wid, (refs, tags) in ways.items():
    k = tags.get("highway") or ("rail" if tags.get("railway") == "rail" else None)
    if k not in W:
        continue
    c = coords(wid)
    if not c or len(c) < 2:
        continue
    g = LineString(c).intersection(BBOX)
    if g.is_empty:
        continue
    for l in getattr(g, "geoms", [g]):
        if l.geom_type != "LineString" or l.length < 0.3:
            continue
        l = l.simplify(0.15)
        roads.setdefault(k, []).append([r1(v) for xy in l.coords for v in xy])

lmfoot = {}
for k, (x, y) in lm_xy.items():
    cands = [p for p, h in bpolys if math.hypot(p.centroid.x - x, p.centroid.y - y) < LMR[k]]
    if not cands:
        continue
    big = max(cands, key=lambda p: p.area)
    mrr = list(big.minimum_rotated_rectangle.exterior.coords)
    e = max([(mrr[i], mrr[i + 1]) for i in range(4)], key=lambda ab: math.dist(*ab))
    ang = math.degrees(math.atan2(e[1][1] - e[0][1], e[1][0] - e[0][0])) % 180
    c = big.centroid
    lmfoot[k] = {"c": [r1(c.x), r1(c.y)], "a": round(ang, 1), "area": round(big.area, 1),
                 "r": [round(v, 2) for xy in big.simplify(0.05).exterior.coords[:-1] for v in (xy[0] - c.x, xy[1] - c.y)]}
print(lmfoot)
out = {
    "size": SIZE, "scale": round(1000 / MM_PER_M, -2),
    "bbox": [LON0, LAT0, LON1, LAT1],
    "landmarks": {k: [r1(x), r1(y)] for k, (x, y) in lm_xy.items()},
    "lmfoot": lmfoot, "water": water_out, "parks": parks_out,
    "roads": [{"k": k, "w": W[k], "l": v} for k, v in roads.items()],
    "buildings": buildings,
}
json.dump(out, open(OUT, "w"), separators=(",", ":"))
print("buildings", len(buildings), "roads", sum(len(v) for v in roads.values()), "scale 1:", out["scale"])
