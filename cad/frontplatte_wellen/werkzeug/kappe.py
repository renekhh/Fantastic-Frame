import manifold3d as m3, trimesh, numpy as np
O = "/tmp/claude-0/s/823789888260/scratchpad/fuji_out/"
HOLDER = 10.8          # square lens holder, Camera Module 3 Wide (datasheet)
BARREL = 6.95          # lens barrel diameter (datasheet)
CL = 0.15              # clearance per side
TOP, SKIRT, WALL = 0.8, 1.6, 0.8
inner = HOLDER + 2 * CL; outer = inner + 2 * WALL
# printed upside down: top plate on the bed (z 0..TOP), skirt upwards
plate = m3.Manifold.cube((outer, outer, TOP), True).translate((0, 0, TOP / 2))
skirt = (m3.Manifold.cube((outer, outer, SKIRT), True) - m3.Manifold.cube((inner, inner, SKIRT + 1), True)).translate((0, 0, TOP + SKIRT / 2))
hole = m3.Manifold.cylinder(10, (BARREL + 0.35) / 2, (BARREL + 0.35) / 2, 96).translate((0, 0, -1))
cap = (plate + skirt - hole)
# round the outer corners slightly so it slides into nothing it shouldn't touch
mm = cap.to_mesh(); t = trimesh.Trimesh(mm.vert_properties[:, :3], mm.tri_verts)
print("watertight", t.is_watertight, "size", (t.bounds[1] - t.bounds[0]).round(2), "volume", round(t.volume, 1))
t.apply_translation([20, 20, 0])
t.export(O + "kamera_kappe_schwarz.3mf")
