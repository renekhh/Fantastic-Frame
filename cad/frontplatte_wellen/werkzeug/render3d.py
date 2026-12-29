import sys; sys.path.insert(0, "/tmp/claude-0/s/823789888260/scratchpad/fuji_work")
import numpy as np, sig
from scipy import ndimage as ndi
from PIL import Image, ImageFilter
D = "/tmp/claude-0/s/823789888260/scratchpad/fuji_work/"; O = "/tmp/claude-0/s/823789888260/scratchpad/fuji_out/"
SIZE, BASE, RELIEF, HOLE_D, CONE = 226.4, 2.0, 1.5, 12.0, 62.0
RING_R0, RING_R1, SIG_T, SIG_SCALE, SIG_POS = 13.0, 20.0, 0.5, 0.75, (-101.0, -100.0)
P = 0.2; n = int(round(SIZE / P)) + 1
h = np.load(D + "wave_final.npy"); lo, hi = np.percentile(h, [0.3, 99.7]); h = np.clip((h - lo) / (hi - lo), 0, 1)
yy, xx = np.mgrid[0:n, 0:n] * ((h.shape[0] - 1) / (n - 1))
Hn = ndi.map_coordinates(h, [yy, xx], order=1)
X = np.linspace(-SIZE / 2, SIZE / 2, n); Y = np.linspace(SIZE / 2, -SIZE / 2, n); XX, YY = np.meshgrid(X, Y); R = np.hypot(XX, YY)
t = np.clip((R - RING_R0) / (RING_R1 - RING_R0), 0, 1); t = t * t * (3 - 2 * t)
Z = BASE + t * Hn * RELIEF + (1 - t) * 0.35
snow = np.zeros((n, n), bool)
from PIL import Image as _I
SIGX0, SIGY1, ang = np.load(D + "sigplace.npy")
sm, slo, shi = sig.render(0.55, wmul=1.0 / 0.55 * 0.75)
sm = np.array(_I.fromarray((sm * 255).astype(np.uint8)).rotate(ang, resample=_I.BILINEAR, expand=True)) > 127
cc = ((XX - SIGX0) / sig.PX).astype(int); rr = ((SIGY1 - YY) / sig.PX).astype(int)
ins = (cc >= 0) & (cc < sm.shape[1]) & (rr >= 0) & (rr < sm.shape[0])
sg = np.zeros_like(snow); sg[ins] = sm[rr[ins], cc[ins]]
Z = Z + np.where(sg, SIG_T, 0)
# camera cone: surface drops into the hole
rc = HOLE_D / 2 + Z * np.tan(np.deg2rad(CONE))
cone = R < rc
Z = np.where(cone, np.clip((R - HOLE_D / 2) / np.tan(np.deg2rad(CONE)), 0, None), Z)
gy, gx = np.gradient(Z, P)
nx, ny, nz = -gx, gy, np.ones_like(Z); nn = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
L = np.array([-0.45, 0.55, 0.7]); L /= np.linalg.norm(L)
dif = np.clip((nx * L[0] + ny * L[1] + nz * L[2]) / nn, 0, 1)
Hv = np.array([-0.2, -0.75, 0.62]); Hv = L + Hv / np.linalg.norm(Hv); Hv /= np.linalg.norm(Hv)
spec = np.clip((nx * Hv[0] + ny * Hv[1] + nz * Hv[2]) / nn, 0, 1) ** 40
blue = np.array([28, 62, 128]) / 255; white = np.array([240, 240, 235]) / 255
alb = np.where(snow[..., None] | sg[..., None], white, blue)
col = alb * (0.35 + 0.75 * dif[..., None]) + 0.18 * spec[..., None]
col[R < HOLE_D / 2] = 0.03
col[cone & (R >= HOLE_D / 2)] *= 0.5
def render(fname, xr, yr, tilt_deg, zex, W):
    """painter's-algorithm heightfield render, viewer in front (-Y) looking down at tilt"""
    c0, c1 = np.searchsorted(X, xr); r0, r1 = np.searchsorted(-Y, (-yr[1], -yr[0]))
    Zc, Cc, Yc = Z[r0:r1, c0:c1] * zex, col[r0:r1, c0:c1], Y[r0:r1]
    nr, ncol = Zc.shape
    s = 1.0; th = np.deg2rad(tilt_deg)
    sy = lambda y, z: (-(y - yr[0]) * np.sin(th) - z * np.cos(th))   # screen up = negative
    top = sy(yr[1], Zc.max()); bot = sy(yr[0], 0)
    Hpx = int((bot - top) * s / P) + 20
    img = np.zeros((Hpx, ncol, 3)); img[:] = np.array([233, 230, 223]) / 255
    rows = np.arange(Hpx)[:, None]
    for i in range(nr):                                       # back (top row) to front
        yt = ((sy(Yc[i], Zc[i]) - top) * s / P + 10)
        yb = ((sy(Yc[i], 0) - top) * s / P + 10)
        ytop = np.floor(yt).astype(int)
        lo_ = max(0, ytop.min()); hi_ = min(Hpx, int(np.ceil(yb.max())) + 1)
        m = (rows[lo_:hi_] >= ytop[None]) & (rows[lo_:hi_] <= yb[None])
        blk = img[lo_:hi_]
        cc_ = np.broadcast_to(Cc[i][None], blk.shape)
        blk[m] = cc_[m]
        if i == nr - 1:                                        # front edge of the plate
            side = m & (rows[lo_:hi_] > yt[None] + 1)
            blk[side] = np.array([20, 45, 95]) / 255 * 0.8
        img[lo_:hi_] = blk
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    im = im.resize((W, int(Hpx * W / ncol)), Image.LANCZOS)
    im.save(O + fname); print(fname, im.size)
render("3d_gesamt_rk.png", (-113.2, 113.2), (-113.2, 113.2), 48, 1.6, 1400)
render("3d_ecke_rk2.png", (-108, -76), (-106, -82), 50, 1.0, 1200)

