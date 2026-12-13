"""Exports meshes for the assembly animation (cad/animation/montage.html).
Usage: python cad/tools/animation_export.py <brep_dir from load.py> <out.json>"""
import sys, json, base64, importlib.util
from pathlib import Path
import numpy as np
import cadquery as cq
from OCP.BRepTools import BRepTools
from OCP.BRep import BRep_Builder
from OCP.TopoDS import TopoDS_Shape

d, out = sys.argv[1], sys.argv[2]
spec = importlib.util.spec_from_file_location("t", Path(__file__).parents[1] / "halterungen/src/fanbox_teile.py")
T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)

idx = [l.split("\t") for l in open(f"{d}/index.txt").read().splitlines()]
def load(f):
    s = TopoDS_Shape(); BRepTools.Read_s(s, f, BRep_Builder()); return cq.Shape.cast(s)

def mesh(shape, tol=0.25):
    v, t = shape.tessellate(tol, 0.4)
    p = np.round(np.array([(a.x, a.y, a.z) for a in v]) * 100).astype(np.int16)   # 0.01 mm
    i = np.array(t, dtype=np.uint32).reshape(-1)
    i = i.astype(np.uint16) if len(v) < 65536 else i
    return {"p": base64.b64encode(p.tobytes()).decode(), "i": base64.b64encode(i.tobytes()).decode(),
            "i32": i.dtype == np.uint32}

groups = {
    "rueckwand": ["BACK/BOTTOM_HOUSING"],
    "batteriedeckel": ["BACK/BATTERY_COVER/BATTERY_COVER"],
    "rahmen": ["FRONT/RAHMEN_GEHRUNG"],
    "frontplatte": ["FRONT/HSV/FRONT_PLATE"],
    "alt_lautsprecher": ["BACK/3W/SPEAKER_HOUSING_3W", "BACK/3W/A0040", "BACK/3W/SCREW"],
    "alt_platine": ["BACK/PCBA/", "BACK/BATTERY_PCBA/"],
    "alt_batterien": ["BACK/AA_R6"],
}
res = {}
for g, keys in groups.items():
    shapes = [load(f) for f, p in idx if any(k in p for k in keys)]
    comp = cq.Compound.makeCompound(shapes)
    res[g] = mesh(comp, 1.0 if g.startswith("alt_") else 0.5)
    bb = comp.BoundingBox()
    print(f"{g:18s} n={len(shapes)} z[{bb.zmin:.1f},{bb.zmax:.1f}] x[{bb.xmin:.1f},{bb.xmax:.1f}] {len(res[g]['p'])//1000} kB")

# frame screws (back -> frame) and the two old speaker screws (re-used)
scr = [load(f) for f, p in idx if p == "00_FANTASTIC_FRAME/SCREW_M2D6X10"]
spk = [s for s in scr if abs(s.Center().x) < 1 and (abs(s.Center().y - 44.45) < 1 or abs(s.Center().y + 28.5) < 1)]
oth = [s for s in scr if s not in spk]
def cyl(s):   # screws are drawn as simple cylinders in the browser: x, y, zmin, zmax, head radius
    bb = s.BoundingBox()
    return [round((bb.xmin + bb.xmax) / 2, 2), round((bb.ymin + bb.ymax) / 2, 2), round(bb.zmin, 2),
            round(bb.zmax, 2), round(max(bb.xlen, bb.ylen) / 2, 2)]
res["rahmen_schrauben"] = [cyl(s) for s in oth]
res["sockel_schrauben"] = [cyl(s) for s in spk]
res["platinen_schrauben"] = [cyl(load(f)) for f, p in idx if p.endswith("BACK/PCBA/SCREW_M1D7X5") or p.endswith("SCREW_PB1D7X5")]

for n in ("kamera_sockel", "kamera_kopf", "pi_platte", "radar_halter"):
    res[n] = mesh(getattr(T, n)().val(), 0.08)

z_lens, z_cam_pcb, z_head_top, z_head_bot = T._z_levels()
res["k"] = {k: getattr(T, k) for k in (
    "CAM_W", "CAM_H", "CAM_HOLES", "CAM_LENS_FROM_TOP", "CAM_HEIGHT", "RING_OD", "RING_ID", "RING_THK",
    "Z_RING_TOP", "RADAR_W", "RADAR_H", "RADAR_CENTER", "Z_RADAR_FRONT", "RADAR_PCB", "Z_RADAR_FLOOR", "PI_L", "PI_W",
    "PI_HOLE_DX", "PI_HOLE_DY", "PI_STANDOFF", "PI_CENTER", "PI_PWR_X", "Z_PCB_BOSS_TOP", "PCB_SCREW_BOSSES",
    "HEAD_SCREWS", "SPK_BOSSES", "Z_SPK_BOSS_TOP", "Z_ACRYL_BACK", "HEAD_T")}
res["k"].update(z_lens=z_lens, z_cam_pcb=z_cam_pcb, z_head_top=z_head_top, z_head_bot=z_head_bot)
Path(out).write_text(json.dumps(res))
print("total", Path(out).stat().st_size // 1024, "kB")
