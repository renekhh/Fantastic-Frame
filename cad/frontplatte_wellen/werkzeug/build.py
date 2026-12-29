import numpy as np, trimesh, manifold3d as m3
from scipy import ndimage as ndi
from PIL import Image
D = "/tmp/claude-0/s/823789888260/scratchpad/fuji_work/"; O = "/tmp/claude-0/s/823789888260/scratchpad/fuji_out/"
SIZE, BASE, RELIEF = 226.4, 2.0, 1.5
HOLE_D, CONE_DEG = 12.0, 62.0          # camera opening at the back, widening to the front
RING_R0, RING_R1 = 13.0, 20.0          # calm flat ring around the camera, blending into the waves
h = np.load(D + "wave_final.npy")
lo, hi = np.percentile(h, [0.3, 99.7])
h = np.clip((h - lo) / (hi - lo), 0, 1) * RELIEF
# resample to 0.4 mm grid
STEP = 0.4
n = int(round(SIZE / STEP)) + 1
src = h.shape[0]
yy, xx = np.mgrid[0:n, 0:n] * ((src - 1) / (n - 1))
H = ndi.map_coordinates(h, [yy, xx], order=1)
X = np.linspace(-SIZE / 2, SIZE / 2, n); Y = np.linspace(SIZE / 2, -SIZE / 2, n)   # row 0 = top edge
XX, YY = np.meshgrid(X, Y); R = np.hypot(XX, YY)
t = np.clip((R - RING_R0) / (RING_R1 - RING_R0), 0, 1); t = t * t * (3 - 2 * t)
ringh = 0.35                            # flat ring sits slightly above the base
H = t * H + (1 - t) * ringh
Z = BASE + H
# watertight mesh: top grid + bottom grid + walls
idx = np.arange(n * n).reshape(n, n)
top = np.c_[XX.ravel(), YY.ravel(), Z.ravel()]
bot = np.c_[XX.ravel(), YY.ravel(), np.zeros(n * n)]
V = np.vstack([top, bot]); off = n * n
a, b, c, d = idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel()
F = [np.c_[a, c, b], np.c_[b, c, d],                      # top (normal +z, rows go -y)
     np.c_[a + off, b + off, c + off], np.c_[b + off, d + off, c + off]]
ring = np.r_[idx[0, :], idx[1:, -1], idx[-1, -2::-1], idx[-2:0:-1, 0]]
for i in range(len(ring)):
    p, q = ring[i], ring[(i + 1) % len(ring)]
    F.append(np.array([[p, p + off, q], [q, p + off, q + off]]))
F = np.vstack(F)
mesh = trimesh.Trimesh(V, F, process=True)
if mesh.volume < 0:
    mesh.invert()
print("winding ok", mesh.is_winding_consistent, "is_volume", mesh.is_volume)
if not mesh.is_winding_consistent:
    trimesh.repair.fix_winding(mesh)
    if mesh.volume < 0: mesh.invert()
print("after fix", mesh.is_winding_consistent, mesh.is_volume)
print("watertight", mesh.is_watertight, "volume cm3", round(mesh.volume / 1000, 1))
H_ = BASE + RELIEF + 2
r_top = HOLE_D / 2 + H_ * np.tan(np.deg2rad(CONE_DEG))
cone = trimesh.creation.cone(radius=1, height=1, sections=128)   # placeholder replaced below
ang = np.linspace(0, 2 * np.pi, 128, endpoint=False)
ringb = np.c_[HOLE_D / 2 * np.cos(ang), HOLE_D / 2 * np.sin(ang), np.full(128, -0.5)]
ringt = np.c_[r_top * np.cos(ang), r_top * np.sin(ang), np.full(128, H_ - 0.5)]
cv_ = np.vstack([ringb, ringt, [[0, 0, -0.5], [0, 0, H_ - 0.5]]])
cf = []
for i in range(128):
    j = (i + 1) % 128
    cf += [[i, j, 128 + j], [i, 128 + j, 128 + i], [256, j, i], [257, 128 + i, 128 + j]]
cone = trimesh.Trimesh(cv_, cf, process=True); cone.fix_normals()
print("cone watertight", cone.is_watertight, cone.volume > 0)
out = mesh.difference(cone, engine="manifold")
print("final watertight", out.is_watertight, "faces", len(out.faces), "bounds", out.bounds.round(2).tolist())
out.export(O + "fanbox_front_wellen.stl")
out.export(O + "fanbox_front_wellen.3mf")
# preview: shaded top view
hh = Z.copy(); hh[R < HOLE_D / 2 + (Z - 0) * np.tan(np.deg2rad(CONE_DEG)) * 0 + HOLE_D / 2 * 0 + (BASE) * np.tan(np.deg2rad(CONE_DEG)) + HOLE_D / 2 * 0] = np.nan
gy, gx = np.gradient(np.nan_to_num(Z), STEP)
nx, ny, nz = -gx, gy, np.ones_like(Z); nn = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
L = np.array([-0.5, 0.6, 0.62]); L /= np.linalg.norm(L)
sh = (nx * L[0] + ny * L[1] + nz * L[2]) / nn
img = np.clip((sh - 0.55) / 0.5, 0, 1)
col = (np.stack([img * 60 + 25, img * 75 + 30, img * 95 + 40], -1)).astype(np.uint8)   # dark blue-grey like PLA
hole = R < HOLE_D / 2 + BASE * np.tan(np.deg2rad(CONE_DEG))
cone_top = HOLE_D / 2 + (BASE + ringh) * np.tan(np.deg2rad(CONE_DEG))
col[R < cone_top] = (np.array([40, 40, 46]) * 0.8).astype(np.uint8)
col[R < HOLE_D / 2] = [5, 5, 5]
Image.fromarray(col).resize((1000, 1000)).save(O + "vorschau_wellen.png")
