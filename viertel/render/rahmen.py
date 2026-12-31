"""Schritt 2: rendert den Entwurf aus karte.js fotorealistisch im echten Rahmen (Blender als Python-Paket, Cycles).
Aufruf: python3 render/rahmen.py ORDNER bild.jpg [Breite 1200] [Samples 48]     Braucht: pip install bpy opencv-python-headless shapely"""
import sys,os,json,base64,math,time,bpy,cv2,shapely,numpy as np
from mathutils import Vector
ordner,ziel=sys.argv[1:3]; W=int(sys.argv[3]) if len(sys.argv)>3 else 1200; N=int(sys.argv[4]) if len(sys.argv)>4 else 48; t0=time.time()
e=json.load(open(ordner+'/entwurf.json')); P=226.4; Z0=2.74          # Bildfläche in mm, Oberkante der Grundplatte im Rahmen
HMAX=48; STUFEN=[1.6,2,2.2,2.4,2.8,*(round(3.6+.8*i,1) for i in range(12)),*range(14,47,2)]   # Höhen wie in karte.js, Rahmenkante bei 4
RETRO=e.get('stil')=='abenteuer'
if RETRO: STUFEN=[round(.4*i,1) for i in range(2,34)]      # Retro-Adventure: 0,4-mm-Stufen wie in abenteuer.js
bpy.ops.wm.read_factory_settings(use_empty=True); sz=bpy.context.scene
lin=lambda h:[(lambda c:c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4)(int(h.lstrip('#')[i:i+2],16)/255) for i in(0,2,4)]+[1]
def material(name,farbe=None,rauh=.5,glanz=.25):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value=rauh; b.inputs['Specular IOR Level'].default_value=glanz
    if farbe: b.inputs['Base Color'].default_value=lin(farbe)
    return m,m.node_tree,b
def dazu(name,daten): o=bpy.data.objects.new(name,daten); sz.collection.objects.link(o); return o
# Druck: die Farbe kommt aus dem Bild (Stelle aus der UV-Karte, damit Wände die Dachfarbe haben), dazu feine Druckbahnen
druck,n,b=material('Druck',rauh=.62); uv=n.nodes.new('ShaderNodeUVMap'); uv.uv_map='UVMap'; bi=n.nodes.new('ShaderNodeTexImage'); bi.image=bpy.data.images.load(os.path.abspath(ordner+'/farbe.png')); bi.extension='EXTEND'; n.links.new(uv.outputs[0],bi.inputs[0]); n.links.new(bi.outputs[0],b.inputs['Base Color'])
ko=n.nodes.new('ShaderNodeNewGeometry'); dr=n.nodes.new('ShaderNodeMapping'); dr.inputs['Rotation'].default_value=(0,0,math.radians(45)); we=n.nodes.new('ShaderNodeTexWave'); we.inputs['Scale'].default_value=.314/.42; bu=n.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.12; bu.inputs['Distance'].default_value=.05
n.links.new(ko.outputs['Position'],dr.inputs[0]); n.links.new(dr.outputs[0],we.inputs[0]); n.links.new(we.outputs['Fac'],bu.inputs['Height']); n.links.new(bu.outputs[0],b.inputs['Normal'])
def uvkarte(g,xy): g.uv_layers.new(name='UVMap').data.foreach_set('uv',(xy/P+.5).astype(np.float32).ravel())
def kasten(name,r,z0,z1,mat):
    g=bpy.data.meshes.new(name); g.from_pydata([(x*r,y*r,z) for z in(z0,z1) for x,y in((-1,-1),(1,-1),(1,1),(-1,1))],[],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]); g.materials.append(mat); dazu(name,g); return g
g=kasten('Platte',P/2,Z0-1.6,Z0,druck); uvkarte(g,np.array([g.vertices[l.vertex_index].co[:2] for l in g.loops]))
# Höhenstufen: Umrisse aus hoehe.png, jede Stufe sitzt auf der darunter
H=cv2.imread(ordner+'/hoehe.png',0).astype(np.float32)/255*HMAX; S=H.shape[0]; punkte=0
mm=lambda r: np.column_stack(((r[:,0]+.5)/S-.5,.5-(r[:,1]+.5)/S))*P
for i,z in enumerate(STUFEN):
    u=STUFEN[i-1] if i else 0; maske=(H>(u+z)/2).astype(np.uint8); ringe,hier=cv2.findContours(maske,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); fl={}
    glatt=[cv2.approxPolyDP(r,.5 if RETRO else .9,True)[:,0,:] for r in ringe]
    for k,(q,h) in enumerate(zip(glatt,hier[0] if hier is not None else [])):   # Umriss mit seinen Löchern
        if len(q)<3 or cv2.contourArea(ringe[k])<12: continue
        if h[3]<0: fl.setdefault(k,[None,[]])[0]=mm(q)
        else: fl.setdefault(h[3],[None,[]])[1].append(mm(q))
    v=[]; w=[]; z0,z1=Z0+u-.01,Z0+z
    for a,l in fl.values():
        if a is None: continue
        g=shapely.make_valid(shapely.Polygon(a,l))
        for p in shapely.get_parts(shapely.get_parts(g)):
            if p.geom_type!='Polygon' or p.area<.002: continue
            p=shapely.orient_polygons(p); t=shapely.get_coordinates(shapely.constrained_delaunay_triangles(p)).reshape(-1,4,2)[:,:3]; d1,d2=t[:,1]-t[:,0],t[:,2]-t[:,0]; um=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]<0; t[um]=t[um][:,::-1]
            v.append(np.dstack((t,np.full(t.shape[:2],z1)))); w.append(t)
            for r in (p.exterior,*p.interiors):
                c=np.asarray(r.coords); m,q=c[:-1],c[1:]; o=lambda w,h:np.column_stack((w,np.full(len(w),h))); A,B,C,D=o(m,z0),o(q,z0),o(q,z1),o(m,z1); v+=[np.stack((A,B,C),1),np.stack((A,C,D),1)]; e_=q-m; e_=np.column_stack((-e_[:,1],e_[:,0]))/np.maximum(np.hypot(*e_.T),1e-9)[:,None]*.3; w+=[np.stack((m+e_,q+e_,q+e_),1),np.stack((m+e_,q+e_,m+e_),1)]
    if not v: continue
    v=np.concatenate(v).reshape(-1,3); g=bpy.data.meshes.new(f'Stufe{z}'); f=len(v)//3; g.vertices.add(len(v)); g.vertices.foreach_set('co',v.astype(np.float32).ravel()); g.loops.add(len(v)); g.loops.foreach_set('vertex_index',np.arange(len(v),dtype=np.int32)); g.polygons.add(f); g.polygons.foreach_set('loop_start',np.arange(0,len(v),3,dtype=np.int32)); g.update(calc_edges=True); uvkarte(g,np.concatenate(w).reshape(-1,2)); g.materials.append(druck); dazu(g.name,g); punkte+=f
# echter Rahmen aus den Konstruktionsdaten
ton={'schwarz':'#17171a','weiss':'#eceae6'}.get(e.get('f'),e.get('ton') or '#17171a'); rm,_,_=material('Rahmen',ton,.45); hinten,_,_=material('Rueckwand','#17171a',.6); zmin=0; zmax=0
d=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../citymap/rahmen.json')))
for k in('rahmen','rueckwand'):
    q=d[k]; p=np.frombuffer(base64.b64decode(q['p']),'<i2').reshape(-1,3)/100; i=np.frombuffer(base64.b64decode(q['i']),'<u4' if q.get('i32') else '<u2').reshape(-1,3)
    g=bpy.data.meshes.new(k); g.from_pydata(p.tolist(),[],i.tolist()); g.materials.append(rm if k=='rahmen' else hinten); dazu(k,g); zmin=min(zmin,p[:,2].min()); zmax=max(zmax,p[:,2].max())
# dunkle Wand, die nach außen ins Schwarz ausläuft
wand,n,b=material('Wand',rauh=.9,glanz=.1); ko=n.nodes.new('ShaderNodeNewGeometry'); mp=n.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1/330,1/330,0); mp.inputs['Location'].default_value=(.05,-.12,0); gr=n.nodes.new('ShaderNodeTexGradient'); gr.gradient_type='SPHERICAL'; ra=n.nodes.new('ShaderNodeValToRGB'); ra.color_ramp.interpolation='EASE'
ra.color_ramp.elements[0].color=(0,0,0,1); ra.color_ramp.elements[0].position=.08; ra.color_ramp.elements[1].color=lin('#7d848b'); ra.color_ramp.elements[1].position=.95
n.links.new(ko.outputs['Position'],mp.inputs[0]); n.links.new(mp.outputs[0],gr.inputs[0]); n.links.new(gr.outputs['Fac'],ra.inputs[0]); n.links.new(ra.outputs[0],b.inputs['Base Color']); kasten('Wand',1500,zmin-5,zmin-.2,wand)
def licht(name,pos,nach,groesse,watt,farbe):
    l=bpy.data.lights.new(name,'AREA'); l.size=groesse; l.energy=watt; l.color=farbe; o=dazu(name,l); o.location=pos; o.rotation_euler=(Vector(nach)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
licht('Haupt',(-430,520,640),(0,0,0),170,7.4e6,(1,.97,.93)); licht('Fuell',(420,-300,800),(0,0,0),600,1.7e6,(.95,.96,1))
w=bpy.data.worlds.new('w'); sz.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.8,.84,.92,1); w.node_tree.nodes['Background'].inputs[1].default_value=.16
# Blick: fast von oben, leicht gedreht
dreh,kipp,ab=.10,1.10,900; c=bpy.data.cameras.new('k'); c.sensor_width=36; c.lens=85; c.clip_end=5000; k=dazu('k',c); k.location=(math.sin(dreh)*math.cos(kipp)*ab,-math.cos(dreh)*math.cos(kipp)*ab,math.sin(kipp)*ab); k.rotation_euler=(Vector((0,-4,0))-k.location).to_track_quat('-Z','Y').to_euler(); sz.camera=k
r=sz.render; r.engine='CYCLES'; sz.cycles.device='CPU'; sz.cycles.samples=N; sz.cycles.use_denoising=True; sz.cycles.max_bounces=4; r.resolution_x=W; r.resolution_y=W; sz.view_settings.view_transform='Standard'; r.filepath=os.path.abspath(ziel)
if ziel.endswith('.jpg'): r.image_settings.file_format='JPEG'; r.image_settings.quality=86
else: r.image_settings.file_format='PNG'
t1=time.time(); bpy.ops.render.render(write_still=True); print(f'FERTIG {punkte} Dreiecke, Rahmen z {zmin:.1f}…{zmax:.1f}, Aufbau {t1-t0:.0f} s, Rendern {time.time()-t1:.0f} s, {os.path.getsize(ziel)//1024} KB')
