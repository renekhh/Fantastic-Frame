"""Miami Beach als 3MF für Bambu Studio (P3C mit 7 Werkzeugen): sieben Filamente fest geladen, keine Pause zum Spulenwechsel.
Aufruf: python3 druck_3mf.py karte.json ziel.3mf [farben.json für die Vorschau]
WASSER=3 davor: drei Wassertöne (tief = dünnes Turquoise über Schwarz, mittel = dickes Turquoise, flach = Ice Blue), Häuser in der Straßenfarbe.
PROBE=1 davor: nur ein Streifen 100 × 20 mm mit 1, 2, 3, 4 und 6 Schichten Turquoise über Schwarz.
Alle Höhen liegen auf dem 0,2-mm-Raster, die Farben überlappen sich nicht. Kante 226,0 mm (Rahmenöffnung 226,46 mm)."""
import sys, os, json, zipfile, numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely import set_precision
from shapely.geometry.polygon import orient
from manifold3d import Manifold, CrossSection
karte,ziel=sys.argv[1:3]; m=json.load(open(karte)); R=113.0; H=.2; BASIS=1.6
# Reihenfolge = Werkzeugplatz (Hexcodes laut Hersteller-Tabelle)
FARBE=dict(schwarz=('PLA Basic Black','000000'),haus=('PLA Matte Latte Brown','D3B7A7'),creme=('PLA Matte Desert Tan','E8DBB7'),gruen=('PLA Basic Bambu Green','00AE42'),
           tuerkis=('PLA Basic Turquoise','00B1B7'),pink=('PLA Basic Hot Pink','F5547C'),gold=('PLA Matte Lemon Yellow','F7D959'))
W3=os.environ.get('WASSER')=='3'; PROBE='PROBE' in os.environ; TIEF=.4      # TIEF = Dicke des Turquoise über Schwarz (zwei Schichten)
if W3 or PROBE: FARBE={('eis' if k=='haus' else k):(('PLA Matte Ice Blue','A3D8E1') if k=='haus' else v) for k,v in FARBE.items()}
WZ=7; FIL=[(k,*v) for k,v in FARBE.items()]; nr={k:i for i,k in enumerate(FARBE,1)}
ZU=dict(flach2='tuerkis',flach1='tuerkis',sand='gold',sockel='schwarz',park='gruen',block='haus',block2='haus',pink='pink',strasse='creme',tinte='schwarz',creme='creme',schaum='creme',weiss='creme',sonne='pink',sonne2='gold')
if W3 or PROBE: ZU.update(kontur='schwarz',flach1='eis',block='creme',block2='creme')
platte=box(-R,-R,R,R); r2=lambda h:min(4.0,round(round(h/H+1e-6)*H,2))   # Bildteile höchstens 4,0: bündig mit der Rahmenkante; nur Häuser ragen darüber hinaus
def flaeche(polys,o=(0,0)):
    g=unary_union([Polygon(np.array(p[0]).reshape(-1,2)+o,[np.array(r).reshape(-1,2)+o for r in p[1:]]).buffer(0) for p in polys]); return g.intersection(platte)
oeffnen=lambda g,r:g.buffer(-r,join_style=2).buffer(r,join_style=2)      # wirft alles weg, was schmaler als 2r ist
# Häuserblöcke enden 1,2 mm vor der Kante, abgeschnittene Reste fallen weg; Straßen, Grün und Strand laufen bis an den Rahmen
def rand(n,g):
    if n not in('block','block2','pink'): return g
    ganz=box(-R+1.2,-R+1.2,R-1.2,R-1.2); out=[]
    for p in getattr(g,'geoms',[g]):
        q=p.intersection(ganz)
        if p.within(ganz): out.append(p)
        elif q.area>4: out.append(oeffnen(q,.5))
    return unary_union(out)
L=[(l['m'],rand(l['m'],oeffnen(flaeche(l['p']),.17)),0,round(round(l['h']/H+1e-6)*H,2)) for l in m['layers'] if l['p']]
if W3:      # Häuser und Straßen haben denselben Ton: deshalb eine druckbare schwarze Kontur (0,7 mm) neben jeder Straße, knapp unter Straßenhöhe
    weg=unary_union([g for n,g,_,_ in L if n=='strasse']); saum=weg.buffer(.7,join_style=2,mitre_limit=2); grund=unary_union([g for n,g,_,_ in L if n=='sockel'])
    L=[(n,oeffnen(g.difference(saum),.25) if n in('block','block2','pink','park') else g,a,b) for n,g,a,b in L]+[('kontur',oeffnen(saum.difference(weg).intersection(grund),.17),0,2.0)]
# Schaumkanten: weiße Linie an der Seeseite der Wellenstufen (ersetzt das achte Filament Ice Blue)
land=unary_union([g for n,g,_,_ in L if n in('sand','sockel')]).buffer(1.2); innen=platte.buffer(-.9,join_style=2); schaum=[]
for n,g,a,b in L:
    if n in('flach1','flach2'): schaum.append(('schaum',oeffnen(g.difference(g.buffer(-.85)).difference(land).intersection(innen),.25),r2(b-H),b))
if W3: schaum=[]      # die Farbstufen ersetzen die Schaumlinien
A=[]
for k,Ls in m['art'].items():
    o=m['landmarks'][k]; o=(o['x'],o['y']) if isinstance(o,dict) else tuple(o[:2])
    A+=[(l['m'],oeffnen(flaeche(l['p'],o),.17),r2(l['z0']),r2(l['z1'])) for l in Ls]
hoehen=sorted({0,*(round(v,2) for _,_,a,b in L+A+schaum for v in(a,b))}); teile={f:[] for f in FARBE}
if W3:
    band=unary_union([g for n,g,_,_ in L if n=='flach2']).difference(unary_union([g for n,g,_,_ in L if n!='flach2'])); unten=round(BASIS-TIEF,2)
    teile['tuerkis']+=[(band,.6,unten),(platte,unten,BASIS)]; teile['schwarz']+=[(platte,0,.6),(platte.difference(band),.6,unten)]
else: teile['tuerkis'].append((platte,0,BASIS))
for a,b in zip(hoehen,hoehen[1:]):
    z=(a+b)/2; da=lambda E:[e for e in E if e[2]<z<e[3]]
    # Vorrang: Bildteile (niedrigster zuerst: Kontur unter Schrift), Schaum, dunkler Sockel, sonst das höchste Element
    folge=sorted(da(A),key=lambda e:e[3])+da(schaum)+[e for e in da(L) if e[0]=='sockel']+sorted([e for e in da(L) if e[0]!='sockel'],key=lambda e:-e[3])
    belegt=Polygon(); neu={}
    for n,g,_,_ in folge:
        f=oeffnen(g.difference(belegt),.1)
        if f.is_empty: continue
        belegt=belegt.union(f); k=ZU[n]; k='schwarz' if z<1.2 and k in('haus','gruen','pink') else k; neu.setdefault(k,[]).append(f)
    for f,gs in neu.items(): teile[f].append((set_precision(unary_union(gs),.001),BASIS+a,BASIS+b))
if PROBE:
    teile={f:[] for f in FARBE}
    for i,n in enumerate((1,2,3,4,6)): q=box(-50+20*i,-10,-30+20*i,10); teile['schwarz'].append((q,0,round(1.6-n*H,2))); teile['tuerkis'].append((q,round(1.6-n*H,2),1.6))
    teile={f:s for f,s in teile.items() if s}
def koerper(st):
    out=[]
    for g,a,b in st:
        ringe=[np.array(r.coords)[:-1] for p in getattr(g,'geoms',[g]) if p.geom_type=='Polygon' and p.area>.03 for p in [orient(p)] for r in[p.exterior,*p.interiors]]
        c=CrossSection(ringe) if ringe else None
        if c and not c.is_empty(): out.append(c.extrude(b-a).translate((0,0,a)))
    return Manifold.batch_boolean(out,__import__('manifold3d').OpType.Add)
zeit={f:(min(a for _,a,_ in st),max(b for _,_,b in st)) for f,st in teile.items()}
K=[((f,*FARBE[f]),koerper(teile[f])) for f in teile]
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
V=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../../viertel/druck/p3c_profil.json'))); projekt={**V['5'],**V['7']}
# Die Vorlage hat Basic auf 1, 3, 5, 6 und Matte auf 2, 4, 7: je Platz die Werte der passenden Sorte holen
VON=[0 if v[0].startswith('PLA Basic') else 1 for v in FARBE.values()]
for k,l in projekt.items():
    if isinstance(l,list) and len(l)==7 and l[0]==l[2]==l[4]==l[5]!=l[1]==l[3]==l[6]: projekt[k]=[l[i] for i in VON]; print('je Sorte:',k,projekt[k])
projekt.update(flush_volumes_matrix=['0' if i==j else '280' for i in range(WZ) for j in range(WZ)],flush_volumes_vector=['140']*(2*WZ),extruder_nozzle_count=[str(WZ)],extruder_nozzle_stats=['Standard#%d'%WZ],filament_colour=['#'+f[2] for f in FIL],filament_multi_colour=['#'+f[2] for f in FIL],filament_colour_type=['1']*WZ,filament_map=['1']*WZ,enable_prime_tower='1',wipe_tower_x=['28'],wipe_tower_y=['5'],prime_tower_width='200',prime_tower_rib_wall='0')
with zipfile.ZipFile(ziel,'w',zipfile.ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml','<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    z.writestr('_rels/.rels','<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    z.writestr('3D/3dmodel.model',model); z.writestr('Metadata/model_settings.config',settings); z.writestr('Metadata/project_settings.config',json.dumps(projekt,indent=1))
if len(sys.argv)>3: json.dump([dict(farbe=f[0],hex=f[2],v=np.round(s.to_mesh().vert_properties[:,:3],3).tolist(),t=s.to_mesh().tri_verts.tolist()) for f,s in K],open(sys.argv[3],'w'))
