import numpy as np
from PIL import Image
d = np.load("mesh.npz"); v = d["v1"]
ix = np.round((v[:,0]+116)/0.25).astype(int); iz = np.round((93.25-v[:,2])/0.25).astype(int)
W, H = ix.max()+1, iz.max()+1
mn = np.full((H, W), np.inf); mx = np.full((H, W), -np.inf)
np.minimum.at(mn, (iz, ix), v[:,1]); np.maximum.at(mx, (iz, ix), v[:,1])
print(W, H, np.isfinite(mn).mean())
np.save("mn.npy", mn); np.save("mx.npy", mx)
for name, a in (("mn", mn), ("mx", mx)):
    b = a.copy(); b[~np.isfinite(b)] = np.nan
    lo, hi = np.nanmin(b), np.nanmax(b); print(name, lo, hi)
    img = ((np.nan_to_num(b, nan=lo) - lo) / (hi - lo) * 255).astype(np.uint8)
    Image.fromarray(img).save(name + ".png")
# value histogram along a row in middle
r = mn[H//2]; print(np.round(r[::40], 2))
r = mn[60]; print(np.round(r[::40], 2))
