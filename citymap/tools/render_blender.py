"""Fotorealistisches Produktbild eines City Frames aus der GLB-Szene des Konfigurators.

Ablauf:
  1. Im Konfigurator Motiv, Farben und Klangfläche wählen, dann „3D-Szene für Blender (GLB)“.
  2. Rendern – mit installiertem Blender:
       blender -b -P tools/render_blender.py -- szene.glb bild.png
     oder mit dem Python-Modul bpy (pip install bpy):
       python tools/render_blender.py szene.glb bild.png
  Optionen: --samples 128  --res 1600 1200  --view konfig|schraeg|vorn|oben  --gpu  --blend datei.blend
            --nur-szene  (nur aufbauen, nicht rendern: zum Anschauen und Weiterbauen in Blender)
  3. Im offenen Blender (z. B. per Blender-MCP aus Claude Desktop), ohne Neustart von Blender:
       import sys; sys.argv = ["blender", "--", "~/Downloads/szene.glb", "~/Desktop/bild.png", "--gpu", "--nur-szene"]
       exec(open("/Pfad/zu/render_blender.py").read())
     Die Szene wird geleert und neu aufgebaut; Add-ons (auch Blender-MCP) bleiben verbunden.

Materialien werden über ihre Namen erkannt (cityframe_…): gedruckte Teile werden mattes PLA mit
feinen Schichtlinien, der Stoff bekommt eine Webstruktur, der Rahmen ein seidenmattes Finish.
Mit --blend wird die fertige Szene zusätzlich gespeichert, um sie in Blender weiter zu bearbeiten.
"""
import argparse
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("glb")
ap.add_argument("out")
ap.add_argument("--samples", type=int, default=128)
ap.add_argument("--res", type=int, nargs=2, default=[1600, 1200])
ap.add_argument("--view", default="konfig", choices=["konfig", "schraeg", "vorn", "oben"])
ap.add_argument("--gpu", action="store_true")
ap.add_argument("--blend")
ap.add_argument("--nur-szene", dest="nur_szene", action="store_true")
A = ap.parse_args(argv)
A.glb, A.out = os.path.expanduser(A.glb), os.path.expanduser(A.out)
if A.blend:
    A.blend = os.path.expanduser(A.blend)

if bpy.app.background:
    bpy.ops.wm.read_factory_settings(use_empty=True)
else:
    # Im offenen Blender nicht zurücksetzen (das würde Add-ons wie Blender-MCP trennen): nur die Szene leeren
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras, bpy.data.worlds):
        for d in list(coll):
            if d.users == 0:
                coll.remove(d)
bpy.ops.import_scene.gltf(filepath=A.glb)
sc = bpy.context.scene

# Millimeter -> Meter (echte Größe: Rahmen ca. 25 cm), damit Licht und Schärfentiefe stimmen
for o in list(sc.objects):
    if o.parent is None:
        o.scale = [v * 0.001 for v in o.scale]
        o.location = [v * 0.001 for v in o.location]
bpy.context.view_layer.update()
meshes = [o for o in sc.objects if o.type == "MESH"]
pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
mid = (lo + hi) / 2
print(f"Szene {hi.x - lo.x:.3f} x {hi.y - lo.y:.3f} x {hi.z - lo.z:.3f} m")


def nodes_of(m):
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        nt.links.new(bsdf.outputs[0], out.inputs[0])
    return nt, bsdf


def setin(b, name, v):
    if name in b.inputs:
        b.inputs[name].default_value = v


def pla(m):
    """Mattes PLA mit leichter Lichtstreuung und 0,2-mm-Schichtlinien."""
    nt, b = nodes_of(m)
    setin(b, "Roughness", 0.45)
    setin(b, "Subsurface Weight", 0.12)
    setin(b, "Subsurface Radius", (1.0, 0.9, 0.8))
    setin(b, "Subsurface Scale", 0.0015)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 1 / 0.0002 / 1.0  # eine Welle je 0,2 mm Schicht
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.00003
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])


def fabric(m):
    """Lautsprecherstoff: matt, Glanz an den Fasern, feine Webstruktur."""
    nt, b = nodes_of(m)
    setin(b, "Roughness", 0.9)
    setin(b, "Sheen Weight", 0.6)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    chk = nt.nodes.new("ShaderNodeTexChecker")
    chk.inputs["Scale"].default_value = 900
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    nt.links.new(tc.outputs["Object"], chk.inputs["Vector"])
    nt.links.new(chk.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])


def frame(m):
    nt, b = nodes_of(m)
    setin(b, "Roughness", 0.32)
    setin(b, "Coat Weight", 0.25)


for m in bpy.data.materials:
    n = m.name
    if n.startswith("cityframe_rahmen"):
        frame(m)
    elif n.startswith("cityframe_rueckwand"):
        nodes_of(m)[1].inputs["Roughness"].default_value = 0.7
    elif n.startswith("cityframe_fab"):
        fabric(m)
    elif n.startswith("cityframe_"):
        pla(m)
for o in meshes:  # weiche Normalen vom Export behalten, aber keine Flächenglättung über Kanten
    for p in o.data.polygons:
        p.use_smooth = False

# Tisch und Hintergrund: helle, warmgraue Hohlkehle
bpy.ops.mesh.primitive_plane_add(size=4, location=(mid.x, mid.y, lo.z - 0.0005))
table = bpy.context.object
tm = bpy.data.materials.new("tisch")
_, tb = nodes_of(tm)
tb.inputs["Base Color"].default_value = (0.62, 0.6, 0.57, 1)
tb.inputs["Roughness"].default_value = 0.6
table.data.materials.append(tm)

w = bpy.data.worlds.new("studio")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.75, 0.76, 0.8, 1)
bg.inputs["Strength"].default_value = 0.12


def area(name, loc, power, size, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, "AREA")
    d.energy, d.size, d.color = power, size, color
    o = bpy.data.objects.new(name, d)
    sc.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(mid) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


S = max(hi.x - lo.x, hi.y - lo.y)
area("Softbox", (mid.x - 0.9 * S, mid.y - 0.7 * S, hi.z + 1.6 * S), 7, 0.9 * S, (1.0, 0.97, 0.93))
area("Aufheller", (mid.x + 1.4 * S, mid.y - 0.8 * S, hi.z + 0.6 * S), 1.5, 1.2 * S, (0.92, 0.95, 1.0))
area("Kante", (mid.x + 0.3 * S, mid.y + 1.5 * S, hi.z + 0.9 * S), 3, 0.6 * S)

# Kamera
cam_d = bpy.data.cameras.new("Kamera")
cam = bpy.data.objects.new("Kamera", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
cam_d.lens = 60
# Ziel: Kartenoberfläche (nicht die Turmspitze), damit der Rahmen ganz im Bild bleibt
top = Vector((mid.x, mid.y - 0.06 * (hi.y - lo.y), lo.z + 0.03))
# konfig: wie die Ansicht „Schräg“ im Konfigurator (leicht von links, Süden vorn)
view = {"konfig": (-0.13, -1.6, 1.45), "schraeg": (0.0, -1.65, 1.45), "vorn": (0.0, -2.0, 0.8), "oben": (0.0, -0.25, 2.3)}[A.view]
cam.location = top + Vector(view) * S
cam.rotation_euler = (top - cam.location).to_track_quat("-Z", "Y").to_euler()
cam_d.dof.use_dof = True
cam_d.dof.focus_distance = (top - cam.location).length
cam_d.dof.aperture_fstop = 11

# Cycles
sc.render.engine = "CYCLES"
sc.cycles.samples = A.samples
sc.cycles.use_denoising = True
sc.cycles.use_adaptive_sampling = True
if A.gpu:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            prefs.compute_device_type = t
            prefs.get_devices()
            if any(d.type == t for d in prefs.devices):
                for d in prefs.devices:
                    d.use = True
                sc.cycles.device = "GPU"
                break
        except TypeError:
            continue
sc.render.resolution_x, sc.render.resolution_y = A.res
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = A.out
if A.blend:
    bpy.ops.wm.save_as_mainfile(filepath=A.blend)
if A.nur_szene:
    print("Szene aufgebaut (nicht gerendert). Rendern: F12 oder bpy.ops.render.render(write_still=True)")
else:
    bpy.ops.render.render(write_still=True)
    print("Bild:", A.out)
