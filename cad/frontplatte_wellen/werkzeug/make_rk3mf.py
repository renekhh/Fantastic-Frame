import sys, json; sys.path.insert(0, "/tmp/claude-0/s/823789888260/scratchpad/fuji_work")
import trimesh, bambu3mf
O = "/tmp/claude-0/s/823789888260/scratchpad/fuji_out/"
ps = json.load(open(sys.argv[1]))           # original project settings (untrusted input: only read as JSON)
ps["enable_prime_tower"] = "0"   # plate fills the bed: no room for a prime tower, AMS purges via the chute
body = trimesh.load(O + "teil_wellen.stl"); sig = trimesh.load(O + "teil_signatur.stl")
for m in (body, sig): assert m.is_watertight
bambu3mf.write(O + "fanbox_front_wellen_rk.3mf",
               [("Wellen (schwarz)", body, 1), ("Signatur RK (weiss)", sig, 2)],
               ps, ["#000000", "#FFFFFF"], ps["filament_ids"][:2], ["PLA", "PLA"], ps["filament_settings_id"][:2],
               name="Fanbox Frontplatte Wellen RK", thumb=O + "3d_gesamt_rk.png")
print("ok")
