"""Baut aus einer Schichtenkarte (miami_*.json) eine 3MF für Bambu Studio: 7 Farben, je Farbe ein Bauteil mit fester Filamentnummer.
Aufruf: python3 druck_3mf.py karte.json ziel.3mf [farben.json für render_filament.py]
TEIL=alles      ganze Karte in einem Durchgang, ohne Pause: 7 Farben, Sonne im Logo einfarbig pink (Standard)
TEIL=ohne_logo  Karte mit 0,6 mm tiefer Vertiefung für das Logo, ohne Pause
TEIL=logo       Logo mit Farbverlauf als eigener Druck, passt in die Vertiefung
WERKZEUGE=5     alte Fassung für 5 PrintTools mit zwei Pausen zum Spulenwechsel
Alle Höhen liegen auf dem 0,2-mm-Raster, die Farben überlappen sich nicht."""
import sys, os, json, zipfile, numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely import set_precision
from shapely.geometry.polygon import orient
from manifold3d import Manifold, CrossSection
karte,ziel=sys.argv[1:3]; m=json.load(open(karte)); R=m['plate']/2; H=.2; BASIS=1.6
# Farben (Bambu Lab, Hexcodes laut Händlertabelle)
FARBE=dict(tuerkis=('PLA Basic Turquoise','00B1B7'),weiss=('PLA Matte Ivory White','FFFFFF'),indigo=('PLA Basic Indigo Purple','482960'),grau=('PLA Matte Ash Gray','9B9EA0'),gruen=('PLA Basic Mistletoe Green','3F8E43'),
           pink=('PLA Basic Hot Pink','F5547C'),sand=('PLA Matte Desert Tan','E8DBB7'),violett=('PLA Basic Purple','5E43B7'),orange=('PLA Matte Mandarin Orange','F99963'))
# Werkzeugplätze: je Platz die Farben in Druckreihenfolge. Getauscht wird nur Basic gegen Basic und Matte gegen Matte.
# PAUSEN = Höhe über dem Sockel, vor der die Maschine zum Spulenwechsel anhält
WZ=int(os.environ.get('WERKZEUGE','7')); TEIL=os.environ.get('TEIL','alles'); TASCHE=.6
if WZ==5: PLATZ=[['tuerkis','gruen','violett'],['weiss'],['indigo'],['sand','grau','orange'],['pink']]; PAUSEN=[1.2,3.0]
elif TEIL=='logo': PLATZ=[['tuerkis'],['weiss'],['indigo'],['orange'],['violett'],['pink'],['sand']]; PAUSEN=[]; BASIS=TASCHE
else:     PLATZ=[['tuerkis'],['weiss'],['indigo'],['grau'],['gruen'],['pink'],['sand']]; PAUSEN=[]
FIL=[(p[0],*FARBE[p[0]]) for p in PLATZ]
ZU=dict(flach2='tuerkis',flach1='tuerkis',sand='sand',sockel='indigo',park='gruen',block='grau',block2='grau',pink='pink',strasse='weiss',tinte='indigo',creme='weiss',schaum='weiss',weiss='weiss',violett='violett',pink_='pink',orange='orange')
platte=box(-R,-R,R,R); r2=lambda h:min(4.0,round(round(h/H+1e-6)*H,2))   # höchstens 4,0: bündig mit der Rahmenkante
def flaeche(polys,o=(0,0)):
    g=unary_union([Polygon(np.array(p[0]).reshape(-1,2)+o,[np.array(r).reshape(-1,2)+o for r in p[1:]]).buffer(0) for p in polys]); return g.intersection(platte)
oeffnen=lambda g,r:g.buffer(-r,join_style=2).buffer(r,join_style=2)      # wirft alles weg, was schmaler als 2r ist
L=[(l['m'],oeffnen(flaeche(l['p']),.17),0,r2(l['h'])) for l in m['layers'] if l['p']]
# Schaumkanten: weiße Linie an der Seeseite der Wellenstufen (ersetzt das achte Filament Ice Blue)
land=unary_union([g for n,g,_,_ in L if n in('sand','sockel')]).buffer(1.2); innen=platte.buffer(-.9,join_style=2); schaum=[]
for n,g,a,b in L:
    if n in('flach1','flach2'): schaum.append(('schaum',oeffnen(g.difference(g.buffer(-.85)).difference(land).intersection(innen),.25),r2(b-H),b))
A=[]
for k,Ls in m['art'].items():
    if (TEIL=='logo')!=(k=='logo') and TEIL!='alles': continue
    o=m['landmarks'][k]; o=(o['x'],o['y']) if isinstance(o,dict) else tuple(o[:2])
    for l in list(Ls):      # Sonne: Verlauf in drei Streifen wie im GTA-VI-Logo
        if l['m']!='sonne': continue
        g=flaeche(l['p'],o); x0,y0,x1,y1=g.bounds; h=y1-y0
        for u,v,f in ((0,1,'pink_'),) if WZ==7 and TEIL=='alles' else ((.76,1,'violett'),(.52,.76,'pink_'),(0,.52,'orange')): A.append((f,oeffnen(g.intersection(box(x0,y0+u*h,x1,y0+v*h)),.17),r2(l['z0']),r2(l['z0'])+.4))   # zwei Schichten, damit sie deckt
    A+=[(l['m'],oeffnen(flaeche(l['p'],o),.17),r2(l['z0']),r2(l['z1'])) for l in Ls if l['m'] not in('sonne','sonne2')]
hoehen=sorted({0,*(round(v,2) for _,_,a,b in L+A+schaum for v in(a,b))}); teile={f:[] for f in FARBE}; 
o=m['landmarks']['logo']; fuss=oeffnen(unary_union([flaeche(l['p'],o) for l in m['art']['logo'] if l['z0']==0]),.17)
fuss=unary_union([Polygon(p.exterior) for p in getattr(fuss,'geoms',[fuss]) if p.area>5])
if TEIL=='logo': L=[]; schaum=[]; teile['indigo'].append((fuss.buffer(-.15),0,BASIS))
elif TEIL=='ohne_logo':
    loch=fuss.buffer(.05); print('Kartenteile in der Vertiefung: %.2f mm²'%sum(g.intersection(loch).area for _,g,_,_ in L+schaum))
    L=[(n,g.difference(loch),a,b) for n,g,a,b in L]; schaum=[(n,g.difference(loch),a,b) for n,g,a,b in schaum]
    teile['tuerkis']+=[(platte,0,BASIS-TASCHE),(platte.difference(loch),BASIS-TASCHE,BASIS)]
else: teile['tuerkis'].append((platte,0,BASIS))
for a,b in zip(hoehen,hoehen[1:]):
    z=(a+b)/2; da=lambda E:[e for e in E if e[2]<z<e[3]]
    # Vorrang: Bildteile (niedrigster zuerst: Kontur unter Schrift), Schaum, dunkler Sockel, sonst das höchste Element
    folge=sorted(da(A),key=lambda e:e[3])+da(schaum)+[e for e in da(L) if e[0]=='sockel']+sorted([e for e in da(L) if e[0]!='sockel'],key=lambda e:-e[3])
    belegt=Polygon(); neu={}
    for n,g,_,_ in folge:
        f=oeffnen(g.difference(belegt),.1)
        if f.is_empty: continue
        belegt=belegt.union(f); k=ZU[n]; k='indigo' if z<1.2 and k in('grau','gruen','pink') else k; neu.setdefault(k,[]).append(f)
    for f,gs in neu.items(): teile[f].append((set_precision(unary_union(gs),.001),BASIS+a,BASIS+b))
def koerper(st):
    out=[]
    for g,a,b in st:
        ringe=[np.array(r.coords)[:-1] for p in getattr(g,'geoms',[g]) if p.geom_type=='Polygon' and p.area>.03 for p in [orient(p)] for r in[p.exterior,*p.interiors]]
        c=CrossSection(ringe) if ringe else None
        if c and not c.is_empty(): out.append(c.extrude(b-a).translate((0,0,a)))
    return Manifold.batch_boolean(out,__import__('manifold3d').OpType.Add)
zeit={}   # wann wird welche Farbe gebraucht? Muss zu den Pausen passen
for f,st in teile.items():
    if st: zeit[f]=(min(a for _,a,_ in st)-BASIS,max(b for _,_,b in st)-BASIS)
for p in PLATZ:
    for i,(u,v) in enumerate(zip(p,p[1:])):
        w=PAUSEN[i+len(PAUSEN)-len(p)+1]; assert zeit[u][1]<=w+1e-6 and zeit[v][0]>=w-1e-6,(u,zeit[u],v,zeit[v],w)
nr={f:i+1 for i,p in enumerate(PLATZ) for f in p}
K=[((f,*FARBE[f]),koerper(teile[f])) for f in FARBE if teile[f]]
if TEIL=='logo': K=[(f,k.translate((-o[0],-o[1],0))) for f,k in K]
teil_xml=[]; comp=[]; cfg=[]; summe=0
MX,MY=128,142      # Mitte auf der 256er-Platte: nach hinten gerückt, vorn bleibt Platz für den Reinigungsturm
for i,((k,name,hx),s) in enumerate(K,1):
    q=s.to_mesh(); v=q.vert_properties[:,:3]; t=q.tri_verts; summe+=s.volume()
    print(f'Platz {nr[k]} {name:28s} ab {zeit[k][0]:.1f} bis {zeit[k][1]:.1f} mm {hx} {s.volume()/1000:6.1f} cm³ {len(t):7d} Dreiecke {s.status()}')
    teil_xml.append(f'<object id="{i}" type="model"><mesh><vertices>'+''.join('<vertex x="%.4f" y="%.4f" z="%.4f"/>'%tuple(p) for p in v)+'</vertices><triangles>'+''.join('<triangle v1="%d" v2="%d" v3="%d"/>'%tuple(p) for p in t)+'</triangles></mesh></object>')
    comp.append(f'<component objectid="{i}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>')
    cfg.append(f'<part id="{i}" subtype="normal_part"><metadata key="name" value="Platz {nr[k]} {name}"/><metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/><metadata key="extruder" value="{nr[k]}"/></part>')
ges=Manifold.batch_boolean([s for _,s in K],__import__('manifold3d').OpType.Add); print('Überlappung %.3f mm³, Hülle %s'%(summe-ges.volume(),[round(x,2) for x in ges.bounding_box()]))
model='<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="de-DE" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021"><metadata name="Application">BambuStudio-02.09.02.65</metadata><metadata name="BambuStudio:3mfVersion">1</metadata><resources>'+''.join(teil_xml)+f'<object id="20" type="model"><components>{"".join(comp)}</components></object></resources><build><item objectid="20" transform="1 0 0 0 1 0 0 0 1 {MX} {MY} 0" printable="1"/></build></model>'
settings='<?xml version="1.0" encoding="UTF-8"?><config><object id="20"><metadata key="name" value="Miami Beach"/><metadata key="extruder" value="1"/>'+''.join(cfg)+'</object><plate><metadata key="plater_id" value="1"/><metadata key="plater_name" value="Miami Beach"/><model_instance><metadata key="object_id" value="20"/><metadata key="instance_id" value="0"/></model_instance></plate></config>'
# Vollständige Bambu-Studio-Einstellungen (P3C, 0,4-mm-Düse, 0.20mm Standard, PLA Basic/Matte), von Bambu Studio 2.9.2 selbst erzeugt
V=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'p3c_profil.json'))); projekt={**V['5'],**(V['7'] if WZ==7 else {})}
projekt.update(flush_volumes_matrix=['0' if i==j else '280' for i in range(WZ) for j in range(WZ)],flush_volumes_vector=['140']*(2*WZ),extruder_nozzle_count=[str(WZ)],extruder_nozzle_stats=['Standard#%d'%WZ],filament_colour=['#'+f[2] for f in FIL],filament_multi_colour=['#'+f[2] for f in FIL],filament_colour_type=['1']*WZ,filament_map=['1']*WZ,enable_prime_tower='1',wipe_tower_x=['28'],wipe_tower_y=['5'],prime_tower_width='200',prime_tower_rib_wall='0')
with zipfile.ZipFile(ziel,'w',zipfile.ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml','<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    z.writestr('_rels/.rels','<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    z.writestr('Metadata/custom_gcode_per_layer.xml','<?xml version="1.0" encoding="utf-8"?><custom_gcodes_per_layer><plate><plate_info id="1"/>'+''.join(f'<layer top_z="{BASIS+p+H:.1f}" type="1" extruder="1" color="" extra="Spulen wechseln" gcode="M400 U1"/>' for p in PAUSEN)+'<mode value="MultiAsSingle"/></plate></custom_gcodes_per_layer>')
    z.writestr('3D/3dmodel.model',model); z.writestr('Metadata/model_settings.config',settings); z.writestr('Metadata/project_settings.config',json.dumps(projekt,indent=1))
if len(sys.argv)>3: json.dump([dict(farbe=f[0],hex=f[2],v=np.round(s.to_mesh().vert_properties[:,:3],3).tolist(),t=s.to_mesh().tri_verts.tolist()) for f,s in K],open(sys.argv[3],'w'))
