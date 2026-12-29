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
SIG_T, SIG_SCALE, SIG_POS = 0.5, 0.75, (-101.0, -100.0)   # signature height, size, lower-left corner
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
smask, slo, shi = sig.render(SIG_SCALE)
sx0 = SIG_POS[0] - slo[0]; sy0 = SIG_POS[1] - slo[1]          # shift so that the drawing's lower-left is at SIG_POS
SIGX0, SIGY1 = sx0 + slo[0], sy0 + shi[1]
sig_cs = mask_to_cs(smask, sig.PX, SIGX0, SIGY1, min_area=0.05)
print("signature bounds", sig_cs.bounds(), "area", round(sig_cs.area(), 1))
# --- snow mask: crests, smoothed, not in camera ring, not under the signature
Hs = ndi.gaussian_filter(Hn, 1.2)
W = 45                                   # ~18 mm window = a bit more than one wave
lmax = ndi.gaussian_filter(ndi.maximum_filter(Hs, W), 8); lmin = ndi.gaussian_filter(ndi.minimum_filter(Hs, W), 8)
Hl = (Hs - lmin) / np.maximum(lmax - lmin, 0.05)
cc = ((XX - SIGX0) / sig.PX).astype(int); rr = ((SIGY1 - YY) / sig.PX).astype(int)
ins = (cc >= 0) & (cc < smask.shape[1]) & (rr >= 0) & (rr < smask.shape[0])
sgrid = np.zeros_like(Hl, bool); sgrid[ins] = smask[rr[ins], cc[ins]]
dsig = ndi.distance_transform_edt(~sgrid) * STEP           # mm to the signature
# threshold rises towards camera and signature -> snow lines get thinner and end in points
fade = np.clip(1 - (R - RING_R1) / 22, 0, 1) + np.clip(1 - (dsig - 1.5) / 4, 0, 1)
# slow variation so not every crest carries the same amount of snow
rng = np.random.default_rng(7)
var = ndi.gaussian_filter(rng.standard_normal(Hl.shape), 60); var /= np.abs(var).max()
thr = SNOW_THR + 0.06 * var + 0.35 * np.clip(fade, 0, 1)
snow = (Hl > thr) & (R > RING_R1 + 1) & (dsig > 1.2)
snow = ndi.binary_opening(snow, iterations=1)
snow_cs = mask_to_cs(snow, STEP, -SIZE / 2, SIZE / 2, min_area=3.0)
print("snow area cm2", round(snow_cs.area() / 100, 1), "pieces", len(snow_cs.decompose()))

skin = plate - plate.translate((0, 0, -SNOW_T))
snow3d = skin ^ snow_cs.extrude(20).translate((0, 0, -5))
body = plate - snow3d
sig3d = (plate.translate((0, 0, SIG_T)) - plate) ^ sig_cs.extrude(20).translate((0, 0, -5))
for name, M in (("body", body), ("snow", snow3d), ("sig", sig3d)):
    print(name, "volume cm3", round(M.volume() / 1000, 2), "status", M.status())
meshes = {"Wellen (blau)": to_trimesh(body), "Schnee (weiss)": to_trimesh(snow3d), "Signatur RK": to_trimesh(sig3d)}
sc = trimesh.Scene()
for k, v in meshes.items():
    sc.add_geometry(v, node_name=k, geom_name=k)
sc.export(O + "fanbox_front_wellen_schnee.3mf")
for k, v in meshes.items():
    v.export(O + "teil_" + k.split()[0].lower() + ".stl")
np.save(D + "snowmask.npy", snow)

# --- colour preview (top view, shaded)
P = 0.2; m = int(SIZE / P)
gy_, gx_ = np.gradient(Z, STEP)
Zs = ndi.zoom(Z, m / n, order=1)
sn = ndi.zoom(snow.astype(float), m / n, order=1) > 0.5
# signature raster in preview grid
px = np.linspace(-SIZE / 2, SIZE / 2, Zs.shape[1]); py = np.linspace(SIZE / 2, -SIZE / 2, Zs.shape[0])
PX_, PY_ = np.meshgrid(px, py)
cc = ((PX_ - (sx0 + slo[0])) / sig.PX).astype(int); rr = (((sy0 + shi[1]) - PY_) / sig.PX).astype(int)
inside = (cc >= 0) & (cc < smask.shape[1]) & (rr >= 0) & (rr < smask.shape[0])
sg = np.zeros_like(sn); sg[inside] = smask[rr[inside], cc[inside]]
Zp = Zs + np.where(sg, SIG_T, 0)
gy, gx = np.gradient(Zp, P)
nx, ny, nz = -gx, gy, np.ones_like(Zp); nn = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
L = np.array([-0.5, 0.6, 0.62]); L /= np.linalg.norm(L)
shd = np.clip(((nx * L[0] + ny * L[1] + nz * L[2]) / nn - 0.45) / 0.55, 0, 1)[..., None]
base = np.array([30, 70, 140]); white = np.array([245, 245, 240]); sigc = np.array([245, 245, 240])
col = np.where(sn[..., None], white, base) * (0.45 + 0.55 * shd)
col = np.where(sg[..., None], sigc * (0.55 + 0.45 * shd), col)
RR = np.hypot(PX_, PY_)
col[RR < HOLE_D / 2 + BASE * np.tan(np.deg2rad(CONE_DEG))] *= 0.55
col[RR < HOLE_D / 2] = 8
Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).resize((1000, 1000)).save(O + "vorschau_wellen_schnee.png")
