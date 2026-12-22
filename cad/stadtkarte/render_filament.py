"""Rendert eine Schichtenkarte (miami_*.json) im Fantastic Frame mit Filamentfarben in Blender (Paket bpy, Cycles).
Aufruf: python3 render_filament.py karte.json rahmen.json bild.png [breite] [samples]"""
import sys, json, base64, math, bpy, numpy as np
from mathutils import Vector
karte,rahmen,ziel=sys.argv[1:4]; W=int(sys.argv[4]) if len(sys.argv)>4 else 640; N=int(sys.argv[5]) if len(sys.argv)>5 else 24
# Bambu Lab: Name → Hexcode laut Hersteller-Tabelle (B = PLA Basic, M = PLA Matte)
FIL=dict(tuerkis='00B1B7',eisblau='A3D8E1',sand='E8DBB7',indigo='482960',gruen='3F8E43',grau='9B9EA0',weiss='FFFFFF',pink='F5547C',violett='5E43B7',orange='F99963')
BASIC={'tuerkis','indigo','gruen','pink','violett'}
ZU=dict(flach2='eisblau',flach1='eisblau',sand='sand',sockel='indigo',park='gruen',block='grau',block2='grau',pink='pink',strasse='weiss',
        tinte='indigo',creme='weiss',schaum='weiss',weiss='weiss',sonne2='orange')
bpy.ops.wm.read_factory_settings(use_empty=True); sz=bpy.context.scene; m=json.load(open(karte))
lin=lambda h:[(lambda c:c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4)(int(h[i:i+2],16)/255) for i in(0,2,4)]+[1]
def material(name,hexa,rauh,druck=True):
    M=bpy.data.materials.new(name); M.use_nodes=True; n=M.node_tree; b=next(x for x in n.nodes if x.type=='BSDF_PRINCIPLED')
    c=lin(hexa); c=[min(v,.86) for v in c[:3]]+[1]; b.inputs['Base Color'].default_value=c; b.inputs['Roughness'].default_value=rauh; b.inputs['Specular IOR Level'].default_value=.22
    if druck:   # feine Druckbahnen: 0,42 mm breit, diagonal
        t=n.nodes.new('ShaderNodeTexCoord'); r=n.nodes.new('ShaderNodeMapping'); r.inputs['Rotation'].default_value=(0,0,math.radians(45))
        w=n.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value=1/.42*.314; w.inputs['Distortion'].default_value=.25
        u=n.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value=.16; u.inputs['Distance'].default_value=.05
        n.links.new(t.outputs['Object'],r.inputs[0]); n.links.new(r.outputs[0],w.inputs[0]); n.links.new(w.outputs['Fac'],u.inputs['Height']); n.links.new(u.outputs[0],b.inputs['Normal'])
        k=n.nodes.new('ShaderNodeBevel'); k.samples=4; k.inputs['Radius'].default_value=.09; n.links.new(k.outputs[0],u.inputs['Normal'])   # leicht runde Kanten
    return M
MAT={k:material(k,v,.42 if k in BASIC else .75) for k,v in FIL.items()}
Z0=1.14+1.6   # Oberkante Sockel im Rahmen
from shapely.geometry import Polygon, box
from shapely import constrained_delaunay_triangles
def koerper(name,polys,z0,z1,mat,o=(0,0)):
    v,f,ix=[],[],{}
    def e(x,y,z):
        k=(round(x,4),round(y,4),z)
        if k not in ix: ix[k]=len(v); v.append((x,y,z))
        return ix[k]
    for p in polys:
        g=Polygon(np.array(p[0]).reshape(-1,2),[np.array(r).reshape(-1,2) for r in p[1:]]).buffer(0)
        for q in getattr(g,'geoms',[g]):
            for t in constrained_delaunay_triangles(q).geoms:
                c=list(t.exterior.coords)[:3]
                if not t.exterior.is_ccw: c=c[::-1]
                f.append([e(*w,z1) for w in c])
            for i,ring in enumerate([q.exterior,*q.interiors]):
                c=list(ring.coords)[:-1]
                if ring.is_ccw!=(i==0): c=c[::-1]
                for a,b in zip(c,c[1:]+c[:1]): f.append([e(*a,z0),e(*b,z0),e(*b,z1),e(*a,z1)])
    f=[q for q in f if len(set(q))==len(q)]
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); me.materials.append(MAT[mat]); ob=bpy.data.objects.new(name,me); ob.location=(o[0],o[1],Z0); sz.collection.objects.link(ob)
def kasten(name,x0,x1,y0,y1,z0,z1,mat):
    v=[(x,y,z) for z in(z0,z1) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))]; g=bpy.data.meshes.new(name); g.from_pydata(v,[],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]); g.materials.append(mat); sz.collection.objects.link(bpy.data.objects.new(name,g))
F7=m if isinstance(m,list) else None   # Farbkörper aus druck_3mf.py: genau das, was gedruckt wird
if F7:
    for q in F7:
        g=bpy.data.meshes.new(q['farbe']); g.from_pydata([(x,y,z+Z0-1.6) for x,y,z in q['v']],[],q['t']); g.materials.append(MAT[q['farbe']]); sz.collection.objects.link(bpy.data.objects.new(q['farbe'],g))
    m=dict(plate=226.4,layers=[],art={})
R=m['plate']/2
if not F7: kasten('Sockel',-R,R,-R,R,Z0-1.6,Z0,MAT['tuerkis'])
for l in m['layers']: koerper(l['m'],l['p'],-.02,l['h'],ZU[l['m']])
teile=lambda g:[p for p in getattr(g,'geoms',[g]) if p.geom_type=='Polygon' and p.area>.05]
ringe=lambda p:[list(np.array(r.coords)[:-1].ravel()) for r in[p.exterior,*p.interiors]]
for k,L in m['art'].items():
    o=m['landmarks'][k]
    for l in L:
        if l['m']=='sonne':   # Sonnenuntergang in drei Streifen wie das GTA-VI-Farbspiel: violett, pink, orange
            P=[Polygon(np.array(p[0]).reshape(-1,2),[np.array(r).reshape(-1,2) for r in p[1:]]).buffer(0) for p in l['p']]
            y0=min(p.bounds[1] for p in P); y1=max(p.bounds[3] for p in P); H=y1-y0
            for a,b,f in((.76,1.1,'violett'),(.52,.76,'pink'),(-.1,.52,'orange')): koerper('sonne',[ringe(q) for p in P for q in teile(p.intersection(box(-999,y0+a*H,999,y0+b*H)))],l['z0']-.02,l['z1'],f,o)
        elif l['m']=='sonne2': continue
        else: koerper(k,l['p'],l['z0']-.02,l['z1'],ZU[l['m']],o)
d=json.load(open(rahmen))
for k in('rahmen','rueckwand'):
    q=d[k]; p=np.frombuffer(base64.b64decode(q['p']),'<i2').reshape(-1,3)/100; i=np.frombuffer(base64.b64decode(q['i']),'<u4' if q.get('i32') else '<u2').reshape(-1,3)
    g=bpy.data.meshes.new(k); g.from_pydata(p.tolist(),[],i.tolist()); g.materials.append(material(k,'17171A',.45,False)); sz.collection.objects.link(bpy.data.objects.new(k,g))
    zmin=p[:,2].min() if k=='rahmen' else min(zmin,p[:,2].min())
# Wand, Licht, Kamera
wand=material('Wand','D9D2D6',.9,False); kasten('Wand',-1500,1500,-1500,1500,zmin-5,zmin-.2,wand)
def licht(name,pos,ziel_,gr,watt,farbe):
    l=bpy.data.lights.new(name,'AREA'); l.size=gr; l.energy=watt; l.color=farbe; o=bpy.data.objects.new(name,l); o.location=pos; o.rotation_euler=(Vector(ziel_)-Vector(pos)).to_track_quat('-Z','Y').to_euler(); sz.collection.objects.link(o)
licht('Haupt',(-420,480,620),(0,0,0),220,6.6e6,(1,.97,.93)); licht('Fuell',(500,-150,700),(0,0,0),600,1.7e6,(.95,.96,1))
licht('Pink',(-430,-330,60),(-160,-90,-30),160,9e5,(1,.25,.62)); licht('Tuerkis',(430,330,60),(160,90,-30),160,6e5,(.2,.85,1))
w=bpy.data.worlds.new('w'); sz.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.8,.82,.9,1); w.node_tree.nodes['Background'].inputs[1].default_value=.2
c=bpy.data.cameras.new('k'); c.lens=74; c.clip_end=5000; k=bpy.data.objects.new('k',c); k.location=(75,-330,655); k.rotation_euler=(Vector((1,-6,-6))-k.location).to_track_quat('-Z','Y').to_euler(); sz.collection.objects.link(k); sz.camera=k
# leichte Tiefenunschärfe bleibt aus: das Druckbild soll überall lesbar sein
sz.render.engine='CYCLES'; sz.cycles.device='CPU'; sz.cycles.samples=N; sz.cycles.use_denoising=True; sz.cycles.max_bounces=5
sz.render.resolution_x=W; sz.render.resolution_y=int(W*.9); sz.view_settings.view_transform='Standard'; sz.render.filepath=ziel; sz.render.image_settings.file_format='PNG'
bpy.ops.render.render(write_still=True)
