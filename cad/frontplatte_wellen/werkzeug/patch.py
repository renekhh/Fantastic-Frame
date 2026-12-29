import numpy as np
from PIL import Image
from scipy import ndimage as ndi
mn = np.load("mn.npy")
sub = mn[63:684, 63:866]
from scipy.ndimage import zoom
known0 = (sub > 1.8) & (sub < 2.9)
sub = zoom(np.where(known0, sub, 2.4), (1, 906 / sub.shape[1]), order=1)
known = zoom(known0.astype(float), (1, 906 / known0.shape[1]), order=1) > 0.99
hole = ndi.binary_dilation(~known, iterations=12)
hole[:4, :] = hole[-4:, :] = True; hole[:, :2] = hole[:, -2:] = True
S = 906
cv = np.zeros((S, S)); K = np.zeros((S, S), bool)
r0, c0 = (S - sub.shape[0]) // 2, (S - sub.shape[1]) // 2
cv[r0:r0 + sub.shape[0], c0:c0 + sub.shape[1]] = np.where(~hole, 2.9 - sub, 0)
K[r0:r0 + sub.shape[0], c0:c0 + sub.shape[1]] = ~hole
BAND = 44

def shifted(a, dy, dx, fill=0):
    out = np.full_like(a, fill)
    ys = slice(max(0, -dy), S - max(0, dy)); yd = slice(max(0, dy), S - max(0, -dy))
    xs = slice(max(0, -dx), S - max(0, dx)); xd = slice(max(0, dx), S - max(0, -dx))
    out[yd, xd] = a[ys, xs]
    return out

def fill(target, dys, dxs):
    """copy from (y-dy, x-dx) into target; crossfade in a band around target"""
    global cv, K
    band = ndi.binary_dilation(target, iterations=BAND) & K & ~target
    best = None
    for dy in dys:
        for dx in dxs:
            src = shifted(cv, dy, dx); sk = shifted(K, dy, dx, False)
            if not sk[target].all() or not sk[band].any():
                continue
            m = band & sk
            if m.sum() < 200:
                continue
            e = np.mean((src[m] - cv[m]) ** 2)
            if best is None or e < best[0]:
                best = (e, dy, dx, src, sk)
    e, dy, dx, src, sk = best
    print("shift", dy, dx, "rms", round(np.sqrt(e), 3), flush=True)
    # weight: 1 inside target, falls to 0 across the band
    dist = ndi.distance_transform_edt(~target)
    wgt = np.clip(1 - dist / BAND, 0, 1)
    wgt = 0.5 - 0.5 * np.cos(np.pi * wgt)
    use = (target | band) & sk
    cv[use] = (wgt * src + (1 - wgt) * np.where(K, cv, src))[use]
    K = K | target

# 1) mountain hole (interior unknown parts)
inner = ~K.copy(); inner[:, :16] = False; inner[:, S - 16:] = False; inner[:r0 + 16, :] = False; inner[r0 + sub.shape[0] - 16:, :] = False

from scipy.signal import fftconvolve
# grow only the mountain gap a bit more (its "wash" rim), never towards the plate edges
core = np.zeros_like(K); core[r0 + 40:r0 + sub.shape[0] - 40, 40:S - 40] = True
inner = ndi.binary_dilation(inner, iterations=10) & core | inner
K = K & ~inner
from skimage.restoration import unwrap_phase
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve
# remaining rims of the former summit / slope ends (checked in the shaded preview)
for (ya, yb, xa, xb) in ((315, 420, 320, 510), (485, 555, 765, 835), (475, 535, 65, 135), (555, 600, 240, 290), (560, 600, 415, 450)):
    inner[ya:yb, xa:xb] = True
K = K & ~inner
K0, cv0 = K.copy(), cv.copy()
near = ndi.binary_dilation(inner, iterations=30)
for _pass in range(3):
    cv, K = cv0.copy(), K0 & ~inner
    # --- local phase of the waves with a complex Gabor filter (normalised convolution, ignores the hole)
    k0 = 2 * np.pi / 60.0                   # ~60 px vertical wave length
    ang = np.deg2rad(-12)                   # waves rise to the right -> normal tilted
    yy, xx = np.mgrid[-45:46, -45:46]
    u = -yy * np.cos(ang) + xx * np.sin(ang)
    g = np.exp(-(xx ** 2 + yy ** 2) / (2 * 16.0 ** 2)) * np.exp(1j * k0 * u)
    dmean = cv[K].mean()
    num = fftconvolve(np.where(K, cv - dmean, 0), g, mode="same")
    den = fftconvolve(K.astype(float), np.abs(g), mode="same")
    resp = num / np.maximum(den, 1e-6)
    wrapped = np.angle(resp)
    region = np.zeros_like(K); region[r0 + 2:r0 + sub.shape[0] - 2, 2:S - 2] = True
    okp = K & region & (den > 0.35 * den.max())
    ph = unwrap_phase(np.ma.array(wrapped, mask=~okp))
    phi = np.where(okp, ph.filled(0), np.nan)
    # keep only the biggest connected unwrapped area (unwrap_phase may leave islands)
    lab, n = ndi.label(okp); big = lab == (np.bincount(lab.ravel())[1:].argmax() + 1)
    # --- fill phase in the hole by Laplace (harmonic) interpolation
    todo = (inner | (okp & ~big)) & region
    todo = ndi.binary_dilation(todo, iterations=10) & region
    fixed = big & ~todo
    idx = -np.ones((S, S), int); ys, xs = np.where(todo); idx[ys, xs] = np.arange(len(ys))
    A = lil_matrix((len(ys), len(ys))); bvec = np.zeros(len(ys))
    for k, (y, x) in enumerate(zip(ys, xs)):
        nb = 0
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            yy2, xx2 = y + dy, x + dx
            if not region[yy2, xx2]:
                continue
            if todo[yy2, xx2]:
                A[k, idx[yy2, xx2]] = -1; nb += 1
            elif fixed[yy2, xx2]:
                bvec[k] += ph.data[yy2, xx2]; nb += 1
        A[k, k] = nb if nb else 1
    sol = spsolve(A.tocsr(), bvec)
    phi_full = np.where(fixed, ph.data, np.nan); phi_full[ys, xs] = sol
    # --- wave profile as a function of phase (+ slowly varying mean/amplitude)
    fitm = fixed & K
    P = phi_full[fitm]; V = cv[fitm]
    cols = [np.ones_like(P)] + [f(n * P) for n in range(1, 5) for f in (np.cos, np.sin)]
    coef, *_ = np.linalg.lstsq(np.stack(cols, 1), V, rcond=None)
    def prof(p):
        return coef[0] + sum(coef[2 * n - 1] * np.cos(n * p) + coef[2 * n] * np.sin(n * p) for n in range(1, 5))
    print("profile fit rms", np.sqrt(np.mean((prof(P) - V) ** 2)), flush=True)
    synth = prof(np.nan_to_num(phi_full))
    fillm = todo & ~K | inner
    wgt = ndi.gaussian_filter(ndi.binary_dilation(inner, iterations=10).astype(float), 6)
    wgt = np.where(np.isnan(phi_full), 0, wgt)
    cv = np.where(K, (1 - wgt) * cv + wgt * synth, synth)
    K = K | (inner & ~np.isnan(phi_full))
    print("left after phase fill", (inner & ~K).sum(), flush=True)
    # original pixels that do not follow the wave model (left-over mountain "wash") -> refill
    res = np.abs(np.where(K0 & ~inner, cv0, synth) - synth)
    bad = ndi.binary_dilation((res > 0.22) & near & K0 & ~inner, iterations=8) & core & near
    print("pass", _pass, "bad px", bad.sum(), flush=True)
    if not bad.any():
        break
    inner = inner | bad
# 2) top / bottom strips, 3) left / right strips (in steps)
def strip(sl):
    t = np.zeros((S, S), bool); t[sl] = True; return t & ~K
fill(strip((slice(r0 + 16, r0 + sub.shape[0] - 16), slice(0, 16))), [0], range(-140, -16, 1))
fill(strip((slice(r0 + 16, r0 + sub.shape[0] - 16), slice(S - 16, S))), [0], range(16, 140, 1))
for k in range(0, r0 + 16, 60):
    fill(strip((slice(max(0, r0 + 16 - k - 60), r0 + 16 - k), slice(None))), range(-260, -40, 1), [0]) #T
    fill(strip((slice(r0 + sub.shape[0] - 16 + k, min(S, r0 + sub.shape[0] - 16 + k + 60)), slice(None))), range(40, 260, 1), [0])
print("unfilled", (~K).sum())
np.save("wave_full.npy", cv)
lo, hi = np.percentile(cv, [0.5, 99.5])
Image.fromarray((np.clip((cv - lo) / (hi - lo), 0, 1) * 255).astype(np.uint8)).save("wave_full.png")
