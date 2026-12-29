import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
PX = 0.05                                  # mm per pixel of the signature raster
def catmull(pts, n=40):
    pts = np.asarray(pts, float); P = np.vstack([pts[0], pts, pts[-1]]); out = []
    for i in range(len(P) - 3):
        p0, p1, p2, p3 = P[i:i + 4]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1]); return np.array(out)
# strokes in mm (x right, y up), widths w0 -> peak -> w1 (brush pressure)
STROKES = [
    # R: stem (down stroke, slanted)
    ([(2.0, 15.0), (1.2, 9.0), (0.2, 2.0), (-0.3, -0.5)], (0.9, 2.4, 0.6)),
    # R: bowl + leg in one movement
    ([(1.6, 13.0), (4.5, 16.2), (8.4, 15.4), (8.6, 11.8), (5.2, 8.6), (1.4, 8.0), (4.6, 6.6), (7.2, 2.4), (9.6, 0.2), (11.4, 0.8)], (0.6, 1.9, 0.5)),
    # K: stem
    ([(15.4, 15.6), (14.6, 9.6), (13.6, 2.6), (13.1, -0.2)], (0.9, 2.4, 0.6)),
    # K: arm (top) into the joint
    ([(22.6, 15.8), (19.4, 12.0), (15.6, 8.0), (14.4, 7.4)], (0.6, 1.9, 0.9)),
    # K: leg with flick
    ([(15.8, 8.2), (18.4, 5.0), (21.0, 1.4), (23.4, 0.0), (25.2, 0.9)], (1.0, 2.0, 0.5)),
]
def render(scale=1.0, wmul=1.0):
    pts_all = np.vstack([np.array(p) for p, _ in STROKES]) * scale
    lo = pts_all.min(0) - 3; hi = pts_all.max(0) + 3
    W, H = ((hi - lo) / PX).astype(int) + 1
    img = Image.new("L", (W, H), 0); d = ImageDraw.Draw(img)
    for pts, (w0, wm, w1) in STROKES:
        c = catmull(np.array(pts) * scale)
        seg = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; t = seg / seg[-1]
        w = np.where(t < 0.35, w0 + (wm - w0) * np.sin(t / 0.35 * np.pi / 2), wm + (w1 - wm) * np.sin((t - 0.35) / 0.65 * np.pi / 2)) * scale
        # dense stamping for a smooth brush
        cs = catmull(np.array(pts) * scale, n=400)
        seg = np.r_[0, np.cumsum(np.hypot(*np.diff(cs, axis=0).T))]; tt = seg / seg[-1]
        ww = np.interp(tt, t, w) * wmul
        for (x, y), r in zip(cs, ww / 2):
            px, py = (x - lo[0]) / PX, (hi[1] - y) / PX; rr = r / PX
            d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=255)
    return np.array(img) > 127, lo, hi
if __name__ == "__main__":
    m, lo, hi = render(1.0)
    Image.fromarray((~m * 255).astype(np.uint8)).save("sig_test.png")
    print(m.shape, lo, hi)
