"""STL aus dem Konfigurator → einfarbige Druckdatei (3MF für Bambu Studio, P3C), Straßen leicht vertieft, damit man sie ohne zweite Farbe sieht.
Aufruf: python3 druck/druck3mf.py karte.json modell.stl ziel.3mf "Titel" [--werkzeug 3] [--strasse 0.6] [--luft 0.2]
Braucht: pip install manifold3d numpy. Die Rollen liegen wie beim Teststück in viertel/druck: 1 Black, 2 Gray, 3 Jade White, 4 Bambu Green, 5 Cyan (PLA Basic)."""
import argparse,json,math,os,zipfile,numpy as np
from manifold3d import Manifold,Mesh,CrossSection,OpType,JoinType
a=argparse.ArgumentParser(); a.add_argument('karte'); a.add_argument('stl'); a.add_argument('ziel'); a.add_argument('titel'); a.add_argument('--werkzeug',type=int,default=3); a.add_argument('--strasse',type=float,default=.6); a.add_argument('--luft',type=float,default=.2,help='mm je Seite'); a.add_argument('--kuehl',nargs=2,type=float,help='Kühlblock neben dem Relief: x y (Mitte = 0,0)'); a=a.parse_args()
SOCKEL=1.6; ROLLEN=[('PLA Basic Black','000000'),('PLA Basic Gray','8E9089'),('PLA Basic Jade White','FFFFFF'),('PLA Basic Bambu Green','00AE42'),('PLA Basic Cyan','0086D6')]
karte=json.load(open(a.karte)); d=np.frombuffer(open(a.stl,'rb').read()[84:],dtype=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('x','<u2')]))
v,i=np.unique(d['v'].reshape(-1,3),axis=0,return_inverse=True); k=Manifold(Mesh(v.astype(np.float32),i.reshape(-1,3).astype(np.uint32))); assert not k.is_empty(),k.status(); vorher=k.volume()
if a.strasse:
    Q=[]
    for r in karte['roads']:
        w=max(r['w']*karte['mm_per_m'],.9)/2
        for l in r['l']:
            p=np.array(l,float).reshape(-1,2)
            for b,c in zip(p[:-1],p[1:]):
                L=math.hypot(*(c-b)); 
                if L>1e-6: n=np.array([-(c-b)[1],(c-b)[0]])/L*w; Q.append(CrossSection([np.array([b+n,b-n,c-n,c+n])]))
            Q+=[CrossSection.circle(w,16).translate(tuple(b)) for b in p]
    # nicht unter Häusern und nicht auf schmalen Stegen: die bleiben 1,6 mm stark
    rille=CrossSection.batch_boolean(Q,OpType.Add)-k.slice(SOCKEL+.1).offset(.25,JoinType.Miter); rille=rille^k.slice(SOCKEL-.1).offset(-.8,JoinType.Miter); rille=rille.offset(-.35,JoinType.Round).offset(.35,JoinType.Round).simplify(.02)
    rille=CrossSection.batch_boolean([q for q in rille.decompose() if q.area()>25],OpType.Add)   # kurze Reste sehen wie Fehler aus
    k=k-rille.extrude(1).translate((0,0,SOCKEL-a.strasse)); print('Straßen: %.0f mm² um %.1f mm vertieft'%(rille.area(),a.strasse))
L=karte['plate']/2-a.luft; k=k^Manifold.cube((2*L,2*L,400)).translate((-L,-L,0))   # Luft zum Rahmen: dessen Öffnung ist nur 226,46 mm
teile=k.decompose(); k=max(teile,key=lambda t:t.volume()); weg=vorher and sum(t.volume() for t in teile)-k.volume()
if a.kuehl:   # so hoch wie das Relief: während die Düse ihn druckt, wird die dünne Antennenspitze fest. Steht frei auf der Platte und kommt danach weg.
    x,y=a.kuehl; z=k.bounding_box(); assert max(abs(x)-4,abs(y)-10)>L+2,'Kühlblock muss neben dem Relief stehen'; k=k+Manifold.cube((8,20,z[5]-z[2])).translate((x-4,y-10,z[2]))
q=k.to_mesh(); v=np.round(q.vert_properties[:,:3],4); t=q.tri_verts; b=k.bounding_box(); w=a.werkzeug; n,_=ROLLEN[w-1]
print('Werkzeug %d %s: %.1f × %.1f × %.1f mm, %d Dreiecke, voll %.0f g, lose Krümel weggelassen: %d (%.3f mm³), %s'%(w,n,b[3]-b[0],b[4]-b[1],b[5]-b[2],len(t),k.volume()/1000*1.26,len(teile)-1,weg,k.status()))
netz='<vertices>'+''.join('<vertex x="%.4f" y="%.4f" z="%.4f"/>'%tuple(p) for p in v)+'</vertices><triangles>'+''.join('<triangle v1="%d" v2="%d" v3="%d"/>'%tuple(p) for p in t)+'</triangles>'
modell=f'<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="de-DE" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021"><metadata name="Application">BambuStudio-02.09.02.65</metadata><metadata name="BambuStudio:3mfVersion">1</metadata><resources><object id="1" type="model"><mesh>{netz}</mesh></object><object id="20" type="model"><components><component objectid="1" transform="1 0 0 0 1 0 0 0 1 0 0 0"/></components></object></resources><build><item objectid="20" transform="1 0 0 0 1 0 0 0 1 128 128 {-b[2]:.4f}" printable="1"/></build></model>'
einst=f'<?xml version="1.0" encoding="UTF-8"?><config><object id="20"><metadata key="name" value="{a.titel}"/><metadata key="extruder" value="{w}"/><part id="1" subtype="normal_part"><metadata key="name" value="{w} {n}"/><metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/><metadata key="extruder" value="{w}"/></part></object><plate><metadata key="plater_id" value="1"/><metadata key="plater_name" value="{a.titel}"/><model_instance><metadata key="object_id" value="20"/><metadata key="instance_id" value="0"/></model_instance></plate></config>'
pr=dict(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../viertel/druck/p3c_profil.json')))['5'])
for s,l in pr.items():
    if isinstance(l,list) and len(l)==5 and l[0]==l[2]==l[4]!=l[1]==l[3]: pr[s]=[l[0]]*5   # die Vorlage mischt Basic und Matte
f=['#'+h for _,h in ROLLEN]; pr.update(filament_colour=f,filament_multi_colour=f,filament_colour_type=['1']*5,filament_map=['1']*5,flush_volumes_matrix=['0' if x==y else '280' for x in range(5) for y in range(5)],flush_volumes_vector=['140']*10,extruder_nozzle_count=['5'],extruder_nozzle_stats=['Standard#5'],enable_prime_tower='0')
pr['different_settings_to_system']=['enable_prime_tower']+pr['different_settings_to_system'][1:]
print({s:pr.get(s) for s in('enable_support','layer_height','brim_type','sparse_infill_density')})
ct='<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'
rel='<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'
with zipfile.ZipFile(a.ziel,'w',zipfile.ZIP_DEFLATED) as z:
    for s,x in(('[Content_Types].xml',ct),('_rels/.rels',rel),('3D/3dmodel.model',modell),('Metadata/model_settings.config',einst),('Metadata/project_settings.config',json.dumps(pr,indent=1))): z.writestr(s,x)
