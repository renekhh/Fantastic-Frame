import sys; sys.path.insert(0, "/tmp/claude-0/s/823789888260/scratchpad/fuji_work")
import trimesh, bambu3mf
O = "/tmp/claude-0/s/823789888260/scratchpad/fuji_out/"
body = trimesh.load(O + "teil_wellen.stl"); sig = trimesh.load(O + "teil_signatur.stl")
bambu3mf.write(O + "fanbox_front_wellen_rk_p3c.3mf",
               [("Wellen (schwarz)", body, 1), ("Signatur RK (weiss)", sig, 2)],
               None, ["#000000", "#FFFFFF"], [], [], [],
               name="Fanbox Frontplatte Wellen RK", thumb=O + "3d_gesamt_rk.png")
print("ok")
