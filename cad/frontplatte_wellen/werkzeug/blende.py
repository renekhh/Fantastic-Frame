import manifold3d as m3, trimesh, numpy as np
O = "/tmp/claude-0/s/823789888260/scratchpad/fuji_out/"
# frame coordinates from cad/halterungen/src/fanbox_teile.py
Z_ACRYL_BACK = 1.74 + 0.5
Z_LENS = Z_ACRYL_BACK - 1.5            # 0.74  lens front
Z_PAD = Z_LENS - 3.2                   # -2.46 top of the LED-ring pads
Z_TRAEGER_BOT = -0.56                  # carrier plate of the frame (opening 70x70, Y -25..45)
HOLDER_FRONT = Z_LENS - 2.75           # -2.01 front of the square lens holder (datasheet, Wide)
CAP_TOP = HOLDER_FRONT + 0.8           # -1.21 with the printed cap on it
OD = 48.0                              # like the LED ring: sits inside the centring lips
OD_TOP = 44.0                          # upper part smaller: stays clear of the carrier plate opening
Z_TOP = 1.0                            # below the original thin front plate (1.24)
POCKET = 12.7 + 0.7                    # room for the cap (or the bare 10.8 holder)
Z_POCKET = CAP_TOP + 0.35
HOLE = 6.95 + 0.65                     # lens barrel
seg = 192
lower = m3.Manifold.cylinder(Z_TRAEGER_BOT - 0.15 - Z_PAD, OD / 2, OD / 2, seg).translate((0, 0, Z_PAD))
upper = m3.Manifold.cylinder(Z_TOP - (Z_TRAEGER_BOT - 0.15), OD_TOP / 2, OD_TOP / 2, seg).translate((0, 0, Z_TRAEGER_BOT - 0.15))
disc = lower + upper
pocket = m3.Manifold.cube((POCKET, POCKET, Z_POCKET - Z_PAD + 1), True).translate((0, 0, (Z_PAD - 1 + Z_POCKET) / 2))
hole = m3.Manifold.cylinder(10, HOLE / 2, HOLE / 2, 96).translate((0, 0, Z_PAD - 2))
# soft chamfer at the visible edge of the lens hole (not into the 120 deg view: lens front is 0.26 below)
cham = m3.Manifold.cylinder(0.5, HOLE / 2, HOLE / 2 + 0.6, 96).translate((0, 0, Z_TOP - 0.5 + 1e-3))
# rounded outer top edge
part = disc - pocket - hole - cham
mm = part.to_mesh(); t = trimesh.Trimesh(mm.vert_properties[:, :3], mm.tri_verts)
print("watertight", t.is_watertight, "bounds", t.bounds.round(2).tolist(), "thick", round(Z_TOP - Z_PAD, 2),
      "above pocket", round(Z_TOP - Z_POCKET, 2))
t.apply_translation([0, 0, -Z_PAD]); t.apply_translation([40, 40, 0])   # print as installed: visible face up
t.export(O + "kamera_blende_schwarz.3mf"); t.export(O + "kamera_blende_schwarz.stl")
