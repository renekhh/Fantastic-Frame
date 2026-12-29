import numpy as np, trimesh, manifold3d as m3
from scipy import ndimage as ndi
from skimage import measure
from PIL import Image
import sys; sys.path.insert(0, "/tmp/claude-0/s/823789888260/scratchpad/fuji_work"); import sig
D = "/tmp/claude-0/s/823789888260/scratchpad/fuji_work/"; O = "/tmp/claude-0/s/823789888260/scratchpad/fuji_out/"
SIZE, BASE, RELIEF = 226.4, 2.0, 1.5
HOLE_D, CONE_DEG = 12.0, 62.0
RING_R0, RING_R1 = 13.0, 20.0
SNOW_T, SNOW_THR = 0.6, 0.86           # snow skin thickness / crest level (share of relief)
SIG_T, SIG_SCALE = 0.6, 0.55
SIG_CX, CREST_Y0, CREST_SLOPE, SIG_LIFT = -92.0, -95.9, 0.228, 2.2   # crest y = Y0 + slope*(x+100)   # signature height, size, lower-left corner
STEP = 0.4
h = np.load(D + "wave_final.npy")
lo, hi = np.percentile(h, [0.3, 99.7]); h = np.clip((h - lo) / (hi - lo), 0, 1)
n = int(round(SIZE / STEP)) + 1; src = h.shape[0]
yy, xx = np.mgrid[0:n, 0:n] * ((src - 1) / (n - 1))
Hn = ndi.map_coordinates(h, [yy, xx], order=1)          # 0..1
X = np.linspace(-SIZE / 2, SIZE / 2, n); Y = np.linspace(SIZE / 2, -SIZE / 2, n)
XX, YY = np.meshgrid(X, Y); R = np.hypot(XX, YY)
t = np.clip((R - RING_R0) / (RING_R1 - RING_R0), 0, 1); t = t * t * (3 - 2 * t)
ringh = 0.35
H = t * Hn * RELIEF + (1 - t) * ringh
Z = BASE + H

def grid_mesh(Z):
    idx = np.arange(n * n).reshape(n, n)
    V = np.vstack([np.c_[XX.ravel(), YY.ravel(), Z.ravel()], np.c_[XX.ravel(), YY.ravel(), np.zeros(n * n)]]); off = n * n
    a, b, c, d = idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel()
    F = [np.c_[a, c, b], np.c_[b, c, d], np.c_[a + off, b + off, c + off], np.c_[b + off, d + off, c + off]]
    ring = np.r_[idx[0, :], idx[1:, -1], idx[-1, -2::-1], idx[-2:0:-1, 0]]
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        F.append(np.array([[p, p + off, q], [q, p + off, q + off]]))
    mesh = trimesh.Trimesh(V, np.vstack(F), process=True)
    trimesh.repair.fix_winding(mesh)
    if mesh.volume < 0: mesh.invert()
    assert mesh.is_volume
    return m3.Manifold(m3.Mesh(vert_properties=np.asarray(mesh.vertices, np.float32), tri_verts=np.asarray(mesh.faces, np.uint32)))

def to_trimesh(M):
    mm = M.to_mesh(); return trimesh.Trimesh(mm.vert_properties[:, :3], mm.tri_verts, process=True)

def mask_to_cs(mask, px, x0, y0, min_area=2.0):
    """bool raster (row 0 = top) -> CrossSection in mm; pixel (r,c) centre at (x0 + c*px, y0 - r*px)"""
    pad = np.pad(mask.astype(float), 1)
    cons = [np.c_[x0 + (c[:, 1] - 1) * px, y0 - (c[:, 0] - 1) * px] for c in measure.find_contours(pad, 0.5)]
    cs = m3.CrossSection.even_odd([c[::-1] for c in cons if len(c) > 3])
    cs = cs.simplify(px * 0.3)
    parts = [p for p in cs.decompose() if p.area() >= min_area]
    return m3.CrossSection.batch_boolean(parts, m3.OpType.Add) if parts else m3.CrossSection()

# --- plate with camera cone
plate = grid_mesh(Z)
H_ = BASE + RELIEF + 3
r_top = HOLE_D / 2 + H_ * np.tan(np.deg2rad(CONE_DEG))
cone = m3.Manifold.cylinder(H_, HOLE_D / 2, r_top, 128).translate((0, 0, -0.5))
plate = plate - cone

# --- signature mask (high-res raster)
smask, slo, shi = sig.render(SIG_SCALE, wmul=1.0 / SIG_SCALE * 0.95)
from PIL import Image as _I
ang = np.degrees(np.arctan(CREST_SLOPE))
smask = np.array(_I.fromarray((smask * 255).astype(np.uint8)).rotate(ang, resample=_I.BILINEAR, expand=True)) > 127
cy = CREST_Y0 + CREST_SLOPE * (SIG_CX + 100) + SIG_LIFT * np.cos(np.radians(ang))
cx = SIG_CX - SIG_LIFT * np.sin(np.radians(ang))
SIGX0 = cx - smask.shape[1] / 2 * sig.PX; SIGY1 = cy + smask.shape[0] / 2 * sig.PX
sig_cs = mask_to_cs(smask, sig.PX, SIGX0, SIGY1, min_area=0.05)
print("signature bounds", sig_cs.bounds(), "area", round(sig_cs.area(), 1))
# --- inlay version: black plate with a pocket, separate white "RK" insert (no colour change needed)
CLEAR, TOP_OVER, FLOOR_MIN, DEPTH = 0.12, 0.4, 1.2, 0.8
cc = ((XX - SIGX0) / sig.PX).astype(int); rr = ((SIGY1 - YY) / sig.PX).astype(int)
ins = (cc >= 0) & (cc < smask.shape[1]) & (rr >= 0) & (rr < smask.shape[0])
under = np.zeros_like(Z, bool); under[ins] = smask[rr[ins], cc[ins]]
zmin = Z[ndi.binary_dilation(under, iterations=2)].min()
floor = max(FLOOR_MIN, zmin - DEPTH)
print("surface under RK", round(zmin, 2), "-", round(Z[under].max(), 2), "pocket floor", round(floor, 2))
pocket = sig_cs.offset(CLEAR, m3.JoinType.Round).extrude(10).translate((0, 0, floor))
black = plate - pocket
insert = plate.translate((0, 0, TOP_OVER)) ^ sig_cs.extrude(10).translate((0, 0, floor))
insert = insert.translate((0, 0, -floor))
for name, M in (("black", black), ("insert", insert)):
    print(name, "volume", round(M.volume(), 1), "status", M.status(), "parts", len(M.decompose()))
tb, ti = to_trimesh(black), to_trimesh(insert)
print("insert size", (ti.bounds[1] - ti.bounds[0]).round(2))
tb.export(O + "frontplatte_schwarz_mit_RK_vertiefung.3mf")
ti.apply_translation(-ti.bounds[0] * [1, 1, 0] + [10, 10, 0])
ti.export(O + "RK_einlage_weiss.3mf")
np.save(D + "inlay_info.npy", np.array([floor, SIGX0, SIGY1, ang]))
