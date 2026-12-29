"""Parse the objects of the 3MF object file into numpy arrays (vertices, triangles)."""
import re, sys, numpy as np
src = sys.argv[1]; out = sys.argv[2]
data = open(src, "rb").read()
res = {}
for m in re.finditer(rb'<object id="(\d+)"', data):
    oid = int(m.group(1))
    start = m.start(); end = data.find(b"</object>", start)
    seg = data[start:end]
    v = np.array(re.findall(rb'<vertex x="([-\d.e]+)" y="([-\d.e]+)" z="([-\d.e]+)"', seg), dtype=np.float64)
    t = np.array(re.findall(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', seg), dtype=np.int64)
    res[f"v{oid}"] = v; res[f"t{oid}"] = t
    print(oid, v.shape, t.shape, v.min(0).round(2), v.max(0).round(2))
np.savez(out, **res)
