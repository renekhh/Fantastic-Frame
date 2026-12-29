"""Druckdatei (3MF für Bambu Studio, P3C mit 5 Werkzeugen) aus einem Kartenausschnitt: je Farbe ein wasserdichter Körper, nichts überlappt.
Aufruf: python3 druck/teststueck.py ORDNER ziel.3mf x0 y0 kante [bild.json] [--schicht 0.1] [--glatt 0.1] [--name Titel]     ORDNER kommt aus render/karte.js, Maße in mm auf der Karte (Mitte = 0,0)
Braucht: pip install manifold3d shapely opencv-python-headless"""
import sys,os,json,zipfile,cv2,shapely,numpy as np
from manifold3d import Manifold,CrossSection,OpType
from shapely.geometry import Polygon,box
from shapely.geometry.polygon import orient
def option(n,v):   # --name wert herausnehmen, der Rest bleibt nach Position
    if n not in sys.argv: return v
    i=sys.argv.index(n); v=sys.argv[i+1]; del sys.argv[i:i+2]; return v
SCHICHT=float(option('--schicht',.2)); GLATT=float(option('--glatt',.04));   # glatt: Kanten begradigen (mm), über einem Bildpunkt (0,055) verschwinden die Riffel
NAME=option('--name','Teststück Ottensen')
ordner,ziel=sys.argv[1:3]; X0,Y0,K=map(float,sys.argv[3:6]); P=226.4
FARBE=[('schwarz','PLA Basic Black','000000'),('grau','PLA Basic Gray','8E9089'),('weiss','PLA Basic Jade White','FFFFFF'),('gruen','PLA Basic Bambu Green','00AE42'),('blau','PLA Basic Cyan','0086D6')]
BODEN,WASSER=1.2,1.8; LAND=WASSER+1.6; stufe=lambda h:round(round((WASSER+h)/.2)*.2,2)     # 0,2-mm-Schichten
bild=cv2.cvtColor(cv2.imread(ordner+'/farbe.png'),cv2.COLOR_BGR2RGB).astype(np.int32); hoehe=cv2.imread(ordner+'/hoehe.png',0).astype(np.float32)/255*48; S=bild.shape[0]; je=P/S
a,b=int((X0/P+.5)*S),int((X0+K)/P*S+S/2); c,d=int((.5-(Y0+K)/P)*S),int((.5-Y0/P)*S); bild=bild[c:d,a:b]; hoehe=hoehe[c:d,a:b]; Q=box(0,0,K,K)
rgb=np.array([[int(h[i:i+2],16) for i in(0,2,4)] for _,_,h in FARBE]); farbe=((bild[:,:,None]-rgb)**2).sum(-1).argmin(-1)
kern=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7))       # 0,4 mm: schmaler druckt die Düse nicht
oeffnen=lambda g,r=.2:g.buffer(-r,join_style=2).buffer(r,join_style=2)
def flaeche(m,klein=.35):
    m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_OPEN,kern); m=cv2.copyMakeBorder(m,0,0,0,0,cv2.BORDER_CONSTANT); r,h=cv2.findContours(m,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); A={}
    for i,q in enumerate(r):
        q=q[:,0,:].astype(float)
        if len(q)<4: continue
        q=np.column_stack(((q[:,0]+.5)*K/m.shape[1],K-(q[:,1]+.5)*K/m.shape[0])); A.setdefault(i if h[0][i][3]<0 else h[0][i][3],[]).append((h[0][i][3]>=0,q))
    g=[]
    for l in A.values():
        aus=[q for loch,q in l if not loch]
        if aus: g.append(shapely.make_valid(Polygon(aus[0],[q for loch,q in l if loch])))
    g=shapely.union_all(g).buffer(je/2,join_style=2).simplify(GLATT).buffer(0).intersection(Q); return shapely.union_all([p for p in shapely.get_parts(g) if p.geom_type=='Polygon' and p.area>klein])
def prisma(g,z0,z1):
    g=g.intersection(Q)
    r=[np.array(q.coords)[:-1] for p in shapely.get_parts(g) if p.geom_type=='Polygon' and p.area>.05 for p in[orient(p)] for q in[p.exterior,*p.interiors]]
    return CrossSection(r).extrude(z1-z0).translate((0,0,z0)) if r and z1>z0 else Manifold()
haus=hoehe>3.2; w=lambda f:farbe==f
# Flächen mit Vorrang: Straßen vor Häusern vor Grün vor Wasser; was übrig bleibt, ist der schwarze Grund
strasse=flaeche(w(2)&~haus);
boot=(hoehe>2.15)&(hoehe<2.36); nass=flaeche(cv2.morphologyEx(((hoehe<.8)|boot).astype(np.uint8),cv2.MORPH_CLOSE,kern),1.5)             # Wasserbecken samt allem, was darin steht
land=Q.difference(nass); gruen=oeffnen(flaeche(w(3)&~haus,1).difference(strasse)).intersection(land)
T={f:[] for f,_,_ in FARBE}; T['schwarz'].append(prisma(Q,0,BODEN)); T['blau'].append(prisma(nass,BODEN,WASSER)); T['schwarz'].append(prisma(land,BODEN,LAND))
T['gruen'].append(prisma(gruen,LAND-.6,LAND))
# Schiff: schwarzer Rumpf, weißes Deck, bunte Container; das Kielwasser liegt flach auf dem Wasser
rumpf=oeffnen(flaeche(boot,2).buffer(.3).buffer(-.3),1.6).intersection(nass); welle=flaeche(boot&w(2),.3).difference(rumpf.buffer(.01)).intersection(nass); welle=shapely.union_all([p for p in shapely.get_parts(oeffnen(welle)) if p.area>1.5]); strasse=strasse.difference(flaeche(boot,2).buffer(.1)); deck=flaeche(boot&w(2),.5).intersection(rumpf)
T['schwarz'].append(prisma(rumpf,WASSER,LAND)); T['weiss']+=[prisma(strasse,WASSER,stufe(2.4)),prisma(welle,WASSER,WASSER+.4),prisma(deck,LAND,LAND+.6)]
gruen=gruen.difference(rumpf); last={f:oeffnen(flaeche(boot&w(k),.5)).intersection(rumpf).difference(deck) for f,k in(('gruen',3),('blau',4))}
alle=[]; hoch=0; stufen=sorted({stufe(z) for z in np.unique(np.round(hoehe[haus],1))}); weg=0
for f,i in(('grau',1),('blau',4)):
    m=haus&w(i); 
    if f=='blau': m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,kern)>0
    grund=oeffnen(flaeche(m,.6).difference(strasse)); 
    if f=='blau': grund=grund.difference(alle[0].buffer(.02))
    alle.append(grund); vorher=grund
    for z in stufen:
        g=flaeche(m&(hoehe>z-WASSER-.35),.6).intersection(grund); g=oeffnen(g).buffer(.17,join_style=2).intersection(vorher); g=shapely.union_all([p for p in shapely.get_parts(g) if p.area>(.6 if z<12 else 1.5)])   # hohe Türme brauchen Standfläche
        if g.is_empty: break
        vorher=g; T[f].append(prisma(g,WASSER,z)); hoch=max(hoch,z)
KO={f:Manifold.batch_boolean([q for q in l if not q.is_empty()],OpType.Add) for f,l in T.items()}
# Vorrang räumlich durchsetzen, damit sich kein Körper überlappt
for f,vor in(('grau',('weiss',)),('blau',('weiss','grau')),('gruen',('weiss','grau','blau')),('schwarz',('gruen',))): 
    for v in vor: KO[f]=KO[f]-KO[v]
for f in('weiss','grau','blau'): KO[f]=KO[f]-prisma(rumpf,WASSER,LAND)-Manifold.batch_boolean([prisma(land,BODEN,LAND),prisma(Q,0,BODEN)],OpType.Add)
KO['gruen']=prisma(gruen,LAND-.6,LAND); KO['schwarz']=KO['schwarz']-KO['gruen']
for f,g in last.items(): KO[f]=KO[f]+prisma(g,LAND,LAND+1)
teil=[]; comp=[]; cfg=[]; summe=0
for i,(f,n,h) in enumerate(FARBE,1):
    s=KO[f]; q=s.to_mesh(); v=q.vert_properties[:,:3]-[K/2,K/2,0]; t=q.tri_verts; summe+=s.volume(); bb=s.bounding_box()
    print(f'Werkzeug {i} {n:24s} z {bb[2]:.1f}–{bb[5]:.1f} mm {s.volume()/1000:5.2f} cm³ ≈ {s.volume()/1000*1.26:4.1f} g, {len(t)} Dreiecke, {s.status()}')
    teil.append(f'<object id="{i}" type="model"><mesh><vertices>'+''.join('<vertex x="%.4f" y="%.4f" z="%.4f"/>'%tuple(p) for p in v)+'</vertices><triangles>'+''.join('<triangle v1="%d" v2="%d" v3="%d"/>'%tuple(p) for p in t)+'</triangles></mesh></object>')
    comp.append(f'<component objectid="{i}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>'); cfg.append(f'<part id="{i}" subtype="normal_part"><metadata key="name" value="{i} {n}"/><metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/><metadata key="extruder" value="{i}"/></part>')
ges=Manifold.batch_boolean(list(KO.values()),OpType.Add); print('Überlappung %.4f mm³, zusammenhängende Teile %d, Hülle %s'%(summe-ges.volume(),len(ges.decompose()),[round(x,2) for x in ges.bounding_box()]))
model='<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="de-DE" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021"><metadata name="Application">BambuStudio-02.09.02.65</metadata><metadata name="BambuStudio:3mfVersion">1</metadata><resources>'+''.join(teil)+f'<object id="20" type="model"><components>{"".join(comp)}</components></object></resources><build><item objectid="20" transform="1 0 0 0 1 0 0 0 1 128 140 0" printable="1"/></build></model>'
settings=f'<?xml version="1.0" encoding="UTF-8"?><config><object id="20"><metadata key="name" value="{NAME}"/><metadata key="extruder" value="1"/>'+''.join(cfg)+f'</object><plate><metadata key="plater_id" value="1"/><metadata key="plater_name" value="{NAME}"/><model_instance><metadata key="object_id" value="20"/><metadata key="instance_id" value="0"/></model_instance></plate></config>'
pr=dict(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'p3c_profil.json')))['5'])
n=0
for k,l in pr.items():   # die Vorlage mischt Basic und Matte, hier sind alle fünf Rollen PLA Basic
    if isinstance(l,list) and len(l)==5 and l[0]==l[2]==l[4]!=l[1]==l[3]: pr[k]=[l[0]]*5; n+=1
if SCHICHT!=.2:   # alle Höhen sind Vielfache von 0,2 mm, 0,1 geht also genau auf; die erste Schicht bleibt 0,2
    assert abs(.2/SCHICHT-round(.2/SCHICHT))<1e-6,'Schichthöhe muss 0,2 mm teilen'
    neu=dict(layer_height=SCHICHT,initial_layer_print_height=.2,bottom_shell_layers=round(.6/SCHICHT),top_shell_layers=round(1/SCHICHT)); pr.update({k:str(round(v,2)) for k,v in neu.items()})
    pr['different_settings_to_system']=[';'.join(sorted(neu))]+pr['different_settings_to_system'][1:]
print('auf PLA Basic umgestellt:',n,'Einstellungen'); farben=['#'+h for _,_,h in FARBE]; pr.update(filament_colour=farben,filament_multi_colour=farben,filament_colour_type=['1']*5,filament_map=['1']*5,flush_volumes_matrix=['0' if i==j else '280' for i in range(5) for j in range(5)],flush_volumes_vector=['140']*10,extruder_nozzle_count=['5'],extruder_nozzle_stats=['Standard#5'],enable_prime_tower='1',wipe_tower_x=['98'],wipe_tower_y=['60'],prime_tower_width='60',prime_tower_rib_wall='0')
for k in('filament_settings_id','filament_ids','filament_type','filament_vendor'): print(k,pr.get(k))
ct='<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'
rel='<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'
with zipfile.ZipFile(ziel,'w',zipfile.ZIP_DEFLATED) as z:
    for n,t in(('[Content_Types].xml',ct),('_rels/.rels',rel),('3D/3dmodel.model',model),('Metadata/model_settings.config',settings),('Metadata/project_settings.config',json.dumps(pr,indent=1))): z.writestr(n,t)
if len(sys.argv)>6: json.dump([dict(hex=h,v=np.round(KO[f].to_mesh().vert_properties[:,:3]-[K/2,K/2,0],3).tolist(),t=KO[f].to_mesh().tri_verts.tolist()) for f,_,h in FARBE],open(sys.argv[6],'w'))
