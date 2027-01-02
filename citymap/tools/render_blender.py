"""Fotorealistisches Produktbild eines City Frames aus der GLB-Szene des Konfigurators.

Drei Wege, dieselbe Datei:

  1. Als Blender-Add-on (empfohlen): Blender > Einstellungen > Add-ons > „Von Datenträger installieren“ >
     diese Datei wählen und einschalten. In der 3D-Ansicht Seitenleiste (Taste N) > Reiter „City Frame“ >
     „Empfang starten“. Im Konfigurator dann „An Blender senden“: die aktuelle Ansicht (Motiv, Farben,
     Kamera) erscheint sofort in Blender, mit Licht, Materialien und Kamera wie im Konfigurator.
  2. Aus der Kommandozeile:
       blender -b -P tools/render_blender.py -- szene.glb bild.png
     oder mit dem Python-Modul bpy (pip install bpy):
       python tools/render_blender.py szene.glb bild.png
     Optionen: --samples 128  --res 1600 1200  --view aktuell|konfig|schraeg|vorn|oben  --gpu
               --blend datei.blend  --nur-szene (nur aufbauen, nicht rendern)
               --licht studio|nacht  --tisch hell|holz
  3. Im offenen Blender per Skript (z. B. Blender-MCP aus Claude Desktop):
       import sys; sys.argv = ["blender", "--", "~/Downloads/szene.glb", "~/Desktop/bild.png", "--nur-szene"]
       exec(open("/Pfad/zu/render_blender.py").read())

Kamera: Enthält die GLB die Kamera des Konfigurators (ab dieser Version immer), wird genau diese Ansicht
gerendert („aktuell“, Standard). Die anderen Ansichten stellen eine eigene Produktkamera auf.

Materialien werden über ihre Namen erkannt (cityframe_…): gedruckte Teile werden mattes PLA mit
feinen Schichtlinien, der Stoff bekommt eine Webstruktur, der Rahmen ein seidenmattes Finish.
"""
import argparse
import json
import os
import queue
import sys
import tempfile
import threading

import bpy
from mathutils import Vector

bl_info = {
    "name": "City Frame – Szene aus dem Konfigurator",
    "author": "Fantastic Frame",
    "version": (1, 0, 0),
    "blender": (4, 2, 0),
    "location": "3D-Ansicht > Seitenleiste > City Frame",
    "description": "Empfängt die aktuelle Ansicht des City-Frame-Konfigurators und baut daraus ein Produktfoto",
    "category": "Import-Export",
}

VIEWS = {"konfig": (-0.13, -1.6, 1.45), "schraeg": (0.0, -1.65, 1.45), "vorn": (0.0, -2.0, 0.8), "oben": (0.0, -0.25, 2.3)}


def _nodes_of(m):
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        nt.links.new(bsdf.outputs[0], out.inputs[0])
    return nt, bsdf


def _setin(b, name, v):
    if name in b.inputs:
        b.inputs[name].default_value = v


def _pla(m):
    """Mattes PLA mit leichter Lichtstreuung und 0,2-mm-Schichtlinien."""
    nt, b = _nodes_of(m)
    _setin(b, "Roughness", 0.45)
    _setin(b, "Subsurface Weight", 0.12)
    _setin(b, "Subsurface Radius", (1.0, 0.9, 0.8))
    _setin(b, "Subsurface Scale", 0.0015)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 1 / 0.0002  # eine Welle je 0,2 mm Schicht
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.00003
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])


def _fabric(m):
    """Lautsprecherstoff: matt, Glanz an den Fasern, feine Webstruktur."""
    nt, b = _nodes_of(m)
    _setin(b, "Roughness", 0.9)
    _setin(b, "Sheen Weight", 0.6)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    chk = nt.nodes.new("ShaderNodeTexChecker")
    chk.inputs["Scale"].default_value = 900
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    nt.links.new(tc.outputs["Object"], chk.inputs["Vector"])
    nt.links.new(chk.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])


def _frame(m):
    _, b = _nodes_of(m)
    _setin(b, "Roughness", 0.32)
    _setin(b, "Coat Weight", 0.25)


def _holz(m, b):
    """Geöltes Eichenholz: Jahresringe aus Wellen-Textur, mit Rauschen verzogen, Maserung längs."""
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.6, 9.0, 1.0)
    noise = N.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.0
    noise.inputs["Detail"].default_value = 6.0
    wave = N.new("ShaderNodeTexWave")
    wave.wave_type = "RINGS"
    wave.inputs["Scale"].default_value = 1.3
    wave.inputs["Distortion"].default_value = 14.0
    wave.inputs["Detail"].default_value = 4.0
    wave.inputs["Detail Scale"].default_value = 1.6
    ramp = N.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].color, e[1].color = (0.16, 0.08, 0.035, 1), (0.42, 0.24, 0.12, 1)
    fine = N.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 180.0
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.25
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    L.new(mp.outputs["Vector"], noise.inputs["Vector"])
    L.new(mp.outputs["Vector"], wave.inputs["Vector"])
    L.new(mp.outputs["Vector"], fine.inputs["Vector"])
    L.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    L.new(ramp.outputs["Color"], mix.inputs[6])
    L.new(fine.outputs["Color"], mix.inputs[7])
    L.new(mix.outputs[2], b.inputs["Base Color"])
    L.new(wave.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.42
    _setin(b, "Coat Weight", 0.25)


def _clear_scene():
    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        return
    # Im offenen Blender nicht zurücksetzen (das würde Add-ons wie dieses oder Blender-MCP trennen): nur leeren
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras, bpy.data.worlds):
        for d in list(coll):
            if d.users == 0:
                coll.remove(d)


def build(glb, out=None, samples=128, res=(1600, 1200), view="aktuell", gpu=False, blend=None, render=True,
          licht="studio", tisch="hell"):
    """Szene aus der GLB aufbauen und (optional) rendern. Gibt den Bildpfad zurück.

    licht: "studio" (helles Produktfoto) oder "nacht" (dunkler Raum, warme Tischlampe, kühles Mondlicht)
    tisch: "hell" (warmgraue Fläche) oder "holz" (Holztisch, Rahmen liegt darauf)
    """
    glb = os.path.expanduser(glb)
    out = os.path.expanduser(out or os.path.join(os.path.expanduser("~/Desktop"), "cityframe.png"))
    _clear_scene()
    bpy.ops.import_scene.gltf(filepath=glb)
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

    for m in bpy.data.materials:
        n = m.name
        if n.startswith("cityframe_rahmen"):
            _frame(m)
        elif n.startswith("cityframe_rueckwand"):
            _nodes_of(m)[1].inputs["Roughness"].default_value = 0.7
        elif n.startswith("cityframe_fab"):
            _fabric(m)
        elif n.startswith("cityframe_"):
            _pla(m)
    for o in meshes:  # keine Flächenglättung über Kanten
        for p in o.data.polygons:
            p.use_smooth = False

    # Tisch: der Rahmen liegt flach darauf
    bpy.ops.mesh.primitive_plane_add(size=4, location=(mid.x, mid.y, lo.z - 0.0005))
    table = bpy.context.object
    table.name = "Tisch"
    tm = bpy.data.materials.new("tisch")
    nt, tb = _nodes_of(tm)
    if tisch == "holz":
        _holz(tm, tb)
    else:
        tb.inputs["Base Color"].default_value = (0.62, 0.6, 0.57, 1)
        tb.inputs["Roughness"].default_value = 0.6
    table.data.materials.append(tm)

    w = bpy.data.worlds.new("welt")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]

    def light(kind, name, loc, power, size, color=(1, 1, 1), aim=None):
        d = bpy.data.lights.new(name, kind)
        d.energy, d.color = power, color
        if kind == "AREA":
            d.size = size
        else:
            d.shadow_soft_size = size
        o = bpy.data.objects.new(name, d)
        sc.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector(aim or mid) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return o, d

    S = max(hi.x - lo.x, hi.y - lo.y)
    if licht == "nacht":
        # dunkler Raum, eine warme Schreibtischlampe schräg von links oben, kühles Mondlicht vom Fenster
        bg.inputs["Color"].default_value = (0.02, 0.03, 0.06, 1)
        bg.inputs["Strength"].default_value = 0.06
        _, lamp = light("SPOT", "Tischlampe", (mid.x - 0.75 * S, mid.y + 0.35 * S, hi.z + 1.1 * S), 7, 0.05 * S,
                        (1.0, 0.66, 0.36), aim=(mid.x + 0.1 * S, mid.y - 0.05 * S, lo.z))
        lamp.spot_size, lamp.spot_blend = 1.25, 0.75
        light("AREA", "Mondlicht", (mid.x + 1.6 * S, mid.y + 1.2 * S, hi.z + 0.9 * S), 0.5, 1.4 * S, (0.55, 0.68, 1.0))
        light("AREA", "Raumlicht", (mid.x, mid.y - 1.8 * S, hi.z + 0.8 * S), 0.06, 2.0 * S, (0.75, 0.8, 1.0))
    else:
        bg.inputs["Color"].default_value = (0.75, 0.76, 0.8, 1)
        bg.inputs["Strength"].default_value = 0.12
        light("AREA", "Softbox", (mid.x - 0.9 * S, mid.y - 0.7 * S, hi.z + 1.6 * S), 7, 0.9 * S, (1.0, 0.97, 0.93))
        light("AREA", "Aufheller", (mid.x + 1.4 * S, mid.y - 0.8 * S, hi.z + 0.6 * S), 1.5, 1.2 * S, (0.92, 0.95, 1.0))
        light("AREA", "Kante", (mid.x + 0.3 * S, mid.y + 1.5 * S, hi.z + 0.9 * S), 3, 0.6 * S)

    # Kamera: die mitgelieferte Konfigurator-Kamera („aktuell“) oder eine eigene Produktkamera
    gcam = next((o for o in sc.objects if o.type == "CAMERA"), None)
    rx, ry = res
    if view == "aktuell" and gcam is not None:
        cam = gcam
        sc.camera = cam
        ziel = cam.get("cityframe_ziel")
        top = Vector((ziel[0], -ziel[2], ziel[1])) * 0.001 if ziel else Vector((mid.x, mid.y, lo.z + 0.03))
        aspect = cam.get("cityframe_aspekt")
        if aspect:
            ry = max(1, round(rx / float(aspect)))
        cam.data.sensor_fit = "VERTICAL"
        cam.data.clip_start, cam.data.clip_end = 0.005, 50
    else:
        if gcam is not None:
            bpy.data.objects.remove(gcam, do_unlink=True)
        cam = bpy.data.objects.new("Kamera", bpy.data.cameras.new("Kamera"))
        sc.collection.objects.link(cam)
        sc.camera = cam
        cam.data.lens = 60
        # Ziel: Kartenoberfläche (nicht die Turmspitze), damit der Rahmen ganz im Bild bleibt
        top = Vector((mid.x, mid.y - 0.06 * (hi.y - lo.y), lo.z + 0.03))
        cam.location = top + Vector(VIEWS.get(view, VIEWS["konfig"])) * S
        cam.rotation_euler = (top - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = (top - cam.matrix_world.translation).length
    cam.data.dof.aperture_fstop = 11

    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    if gpu:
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
    sc.render.resolution_x, sc.render.resolution_y = rx, ry
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = out
    if blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.expanduser(blend))
    if not bpy.app.background:  # 3D-Ansicht durch die Kamera schauen lassen
        for win in bpy.context.window_manager.windows:
            for ar in win.screen.areas:
                if ar.type == "VIEW_3D":
                    ar.spaces[0].region_3d.view_perspective = "CAMERA"
    if render:
        if bpy.app.background:
            bpy.ops.render.render(write_still=True)
        else:  # im offenen Blender mit Renderfenster, ohne die Oberfläche einzufrieren
            win = bpy.context.window_manager.windows[0]
            with bpy.context.temp_override(window=win):
                bpy.ops.render.render("INVOKE_DEFAULT", write_still=True)
        print("Bild:", out)
    else:
        print("Szene aufgebaut (nicht gerendert). Rendern: F12")
    return out


# ---------------------------------------------------------------- Add-on: Empfang aus dem Konfigurator
PORT = 47800
# Nur Seiten des Konfigurators dürfen Szenen schicken (lokal, Netlify, Claude-Artifact)
ORIGINS = ("http://localhost", "http://127.0.0.1", "https://cityframe-hamburg.netlify.app", "https://claude.ai")
ORIGIN_SUFFIX = (".claudeusercontent.com", ".claude.ai", "--cityframe-hamburg.netlify.app")
_srv = None
_jobs = queue.Queue()
_state = {"status": "Aus", "last": ""}


def _origin_ok(o):
    if not o:
        return False
    host = o.split("://", 1)[-1].split(":")[0]
    return any(o == a or o.startswith(a + ":") for a in ORIGINS) or (o.startswith("https://") and host.endswith(ORIGIN_SUFFIX))


def _server_cls():
    from http.server import BaseHTTPRequestHandler

    class H(BaseHTTPRequestHandler):
        def _cors(self):
            o = self.headers.get("Origin", "")
            if _origin_ok(o):
                self.send_header("Access-Control-Allow-Origin", o)
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.send_header("Access-Control-Allow-Private-Network", "true")
                self.send_header("Vary", "Origin")

        def _reply(self, code, obj):
            body = json.dumps(obj).encode()
            self.send_response(code)
            self._cors()
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_OPTIONS(self):
            self.send_response(204)
            self._cors()
            self.end_headers()

        def do_GET(self):
            self._reply(200, {"cityframe": True, "version": list(bl_info["version"]), "status": _state["status"]})

        def do_POST(self):
            if not _origin_ok(self.headers.get("Origin", "")):
                return self._reply(403, {"fehler": "Herkunft nicht erlaubt"})
            n = int(self.headers.get("Content-Length", "0"))
            if n <= 0 or n > 300 * 1024 * 1024:
                return self._reply(400, {"fehler": "Leere oder zu große Szene"})
            data = self.rfile.read(n)
            if data[:4] != b"glTF":
                return self._reply(400, {"fehler": "Keine GLB-Datei"})
            from urllib.parse import parse_qs, urlparse
            q = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
            name = "".join(c for c in q.get("name", "cityframe") if c.isalnum() or c in "-_")[:80] or "cityframe"
            _jobs.put((data, name, q.get("render") == "1"))
            self._reply(202, {"ok": True, "name": name})

        def log_message(self, *a):
            pass

    return H


def _poll():
    try:
        data, name, render = _jobs.get_nowait()
    except queue.Empty:
        return 0.5
    try:
        path = os.path.join(tempfile.gettempdir(), name + ".glb")
        with open(path, "wb") as f:
            f.write(data)
        out = os.path.join(os.path.expanduser("~/Desktop"), name + ".png")
        sc = bpy.context.scene
        build(path, out=out, render=render, gpu=True, licht=getattr(sc, "cityframe_licht", "studio"),
              tisch=getattr(sc, "cityframe_tisch", "hell"))
        _state["last"] = name
        _state["status"] = f"Empfangen: {name}" + (" – rendert" if render else "")
    except Exception as e:  # Fehler im Panel zeigen statt den Empfang zu beenden
        _state["status"] = f"Fehler: {e}"
        print("City Frame:", e)
    for win in bpy.context.window_manager.windows:
        for ar in win.screen.areas:
            ar.tag_redraw()
    return 0.5


def start_server():
    global _srv
    if _srv:
        return
    from http.server import ThreadingHTTPServer
    _srv = ThreadingHTTPServer(("127.0.0.1", PORT), _server_cls())
    threading.Thread(target=_srv.serve_forever, daemon=True).start()
    if not bpy.app.timers.is_registered(_poll):
        bpy.app.timers.register(_poll, first_interval=0.5, persistent=True)
    _state["status"] = f"Wartet auf Konfigurator (Port {PORT})"


def stop_server():
    global _srv
    if _srv:
        _srv.shutdown()
        _srv.server_close()
        _srv = None
    if bpy.app.timers.is_registered(_poll):
        bpy.app.timers.unregister(_poll)
    _state["status"] = "Aus"


class CITYFRAME_OT_empfang(bpy.types.Operator):
    bl_idname = "cityframe.empfang"
    bl_label = "Empfang starten/stoppen"
    bl_description = "Nimmt Szenen vom City-Frame-Konfigurator an (nur von diesem Rechner)"

    def execute(self, context):
        try:
            stop_server() if _srv else start_server()
        except OSError as e:
            self.report({"ERROR"}, f"Port {PORT} belegt: {e}")
            return {"CANCELLED"}
        return {"FINISHED"}


class CITYFRAME_OT_render(bpy.types.Operator):
    bl_idname = "cityframe.render"
    bl_label = "Jetzt rendern"
    bl_description = "Rendert die aktuelle Szene auf den Schreibtisch"

    def execute(self, context):
        bpy.ops.render.render("INVOKE_DEFAULT", write_still=True)
        return {"FINISHED"}


class CITYFRAME_PT_panel(bpy.types.Panel):
    bl_label = "City Frame"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "City Frame"

    def draw(self, context):
        col = self.layout.column()
        col.operator("cityframe.empfang", text="Empfang stoppen" if _srv else "Empfang starten",
                     icon="PAUSE" if _srv else "PLAY")
        col.label(text=_state["status"])
        col.separator()
        col.prop(context.scene, "cityframe_licht", text="Licht")
        col.prop(context.scene, "cityframe_tisch", text="Tisch")
        col.separator()
        col.operator("cityframe.render", icon="RENDER_STILL")
        col.label(text="Bild landet auf dem Schreibtisch")


_classes = (CITYFRAME_OT_empfang, CITYFRAME_OT_render, CITYFRAME_PT_panel)


def register():
    for c in _classes:
        bpy.utils.register_class(c)
    bpy.types.Scene.cityframe_licht = bpy.props.EnumProperty(
        items=[("studio", "Studio (hell)", ""), ("nacht", "Nacht (Tischlampe)", "")], default="studio")
    bpy.types.Scene.cityframe_tisch = bpy.props.EnumProperty(
        items=[("hell", "Hell, neutral", ""), ("holz", "Holztisch", "")], default="hell")


def unregister():
    stop_server()
    for c in reversed(_classes):
        bpy.utils.unregister_class(c)


# ---------------------------------------------------------------- Kommandozeile / Skript
if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if argv:
        ap = argparse.ArgumentParser()
        ap.add_argument("glb")
        ap.add_argument("out")
        ap.add_argument("--samples", type=int, default=128)
        ap.add_argument("--res", type=int, nargs=2, default=[1600, 1200])
        ap.add_argument("--view", default="aktuell", choices=["aktuell", "konfig", "schraeg", "vorn", "oben"])
        ap.add_argument("--gpu", action="store_true")
        ap.add_argument("--blend")
        ap.add_argument("--nur-szene", dest="nur_szene", action="store_true")
        ap.add_argument("--licht", default="studio", choices=["studio", "nacht"])
        ap.add_argument("--tisch", default="hell", choices=["hell", "holz"])
        A = ap.parse_args(argv)
        build(A.glb, A.out, A.samples, tuple(A.res), A.view, A.gpu, A.blend, render=not A.nur_szene,
              licht=A.licht, tisch=A.tisch)
    else:  # ohne Argumente im offenen Blender ausgeführt: als Add-on anmelden
        register()
