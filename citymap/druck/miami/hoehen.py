"""Echte Gebäudehöhen für die Schichtenkarte „Echte Karte nah“ (Miami Beach, 1:20.700).
Aufruf: python3 hoehen.py osm-ordner karte_flach.json karte.json     osm-ordner kommt aus osm_laden.py 25.7545 -80.1735 25.8185 -80.1035 osm
Quelle: OpenStreetMap (height, sonst building:levels × 3,2 m, sonst Mittel der Nachbarn). 0,15 mm je Meter, gut 3-fach überhöht."""
import sys,os,re,json,math,collections,numpy as np
import xml.etree.ElementTree as ET
from shapely.geometry import Polygon,LineString,box
from shapely.ops import unary_union,polygonize
from shapely.strtree import STRtree
osm,quelle,ziel=sys.argv[1:4]; m=json.load(open(quelle)); JE=.15; DACH=2.0      # DACH = Höhe eines 0-m-Hauses über dem Sockel
# gleiche Projektion wie der Generator der Karte (gedreht um 17°, Bezug 5th Street / Alton Road)
K=226.4/4690; la0=25.7855; MX=111412.84*math.cos(math.radians(la0))-93.5*math.cos(3*math.radians(la0)); MY=111132.95-559.85*math.cos(2*math.radians(la0))
C,Q=math.cos(math.radians(17)),math.sin(math.radians(17)); AX,AY=(470-627)*226.4/961,(622-960)*226.4/961
def P(la,lo): x,y=(lo+80.1415)*MX*K,(la-25.7745)*MY*K; return x*C+y*Q+AX,-x*Q+y*C+AY
N,W,R={},{},{}
for f in sorted(os.listdir(osm)):
    for _,e in ET.iterparse(f'{osm}/{f}'):
        if e.tag=='node': N[e.get('id')]=P(float(e.get('lat')),float(e.get('lon'))); e.clear()
        elif e.tag in('way','relation'):
            t={x.get('k'):x.get('v') for x in e.findall('tag')}
            if e.tag=='way': W[e.get('id')]=(t,[x.get('ref') for x in e.findall('nd')])
            elif t.get('type')=='multipolygon': R[e.get('id')]=(t,[(x.get('ref'),x.get('role')) for x in e.findall('member') if x.get('type')=='way'])
            e.clear()
line=lambda w:[N[n] for n in W[w][1] if n in N]
def poly(k):
    o=[]
    for w,(t,n) in W.items():
        if k in t and len(n)>3 and n[0]==n[-1] and len(line(w))>3: o.append((Polygon(line(w)).buffer(0),t))
    for t,g in R.values():
        if k in t:
            L=lambda i:unary_union(list(polygonize(unary_union([LineString(line(w)) for w,r in g if w in W and (r=='inner')==i and len(line(w))>1]))))
            a=L(False).difference(L(True)); 
            if not a.is_empty: o.append((a,t))
    return o
def hoehe(t):
    q=re.match(r"\s*([\d.]+)\s*(ft|')?",t.get('height','')) 
    if q and float(q[1])>0: return float(q[1])*(.3048 if q[2] else 1)
    q=re.match(r'\s*([\d.]+)',t.get('building:levels','')); return float(q[1])*3.2 if q and float(q[1])>0 else None
RA=box(-111.8,-111.8,111.8,111.8); PL=box(-113.2,-113.2,113.2,113.2)      # Häuser enden 1,2 mm vor der Rahmenkante
haus=[[g,hoehe(t),t] for g,t in poly('building') if g.intersects(PL) and g.area>.02]; teil=[(g,hoehe(t)) for g,t in poly('building:part') if g.intersects(PL)]
direkt=sum(h is not None for _,h,_ in haus); mit=[q for q in haus if q[1]]; tr=np.array([q[0].centroid.coords[0] for q in mit]); hh=np.array([q[1] for q in mit])
for q in haus:
    if q[1] is None: d=((tr-q[0].centroid.coords[0])**2).sum(1); q[1]=float(np.median(hh[d.argsort()[:9]])) if d.min()<400 else 7.
# Gebäude mit eingetragenen Teilen: Podest auf Höhe des niedrigsten Teils, die Teile einzeln darauf
b=STRtree([q[0] for q in haus]); innen=collections.defaultdict(list)
for g,h in teil:
    if h:
        for i in b.query(g.representative_point(),'within'): innen[i].append(h)
for i,l in innen.items(): haus[i][1]=min(l)
print('Gebäude im Bild',len(haus),'Höhe eingetragen',direkt,'höchstes',sorted(((round(h),t.get('name','')) for _,h,t in haus),reverse=True)[:8])
ring=lambda g:[[[round(v,2) for c in list(r.coords)[:-1] for v in c] for r in[p.exterior,*p.interiors]] for p in getattr(g,'geoms',[g]) if p.geom_type=='Polygon' and p.area>.05]
pol=lambda p:Polygon(np.array(p[0]).reshape(-1,2),[np.array(r).reshape(-1,2) for r in p[1:]]).buffer(0)
auf=lambda g,r:g.buffer(-r,join_style=2).buffer(r,join_style=2)
stufe=lambda z:round(round(z/.4)*.4,1) if z<6 else round(round(z/.8)*.8,1) if z<14 else round(round(z/1.6)*1.6,1)
E=collections.defaultdict(list); alle=[(g,h) for g,h,_ in haus]+[(g,h) for g,h in teil if h]; baum=STRtree([g for g,_ in alle]); duenn=0
for l in m['layers']:
    if l['m'] not in('block','block2','pink'): continue
    for p in l['p']:
        g=pol(p); ga=g; g=auf(g.intersection(RA),.4)
        if g.is_empty or (not ga.within(RA) and g.area<.5*ga.area and g.area<4): continue
        art='pink' if l['m']=='pink' else 'block'; hs=[alle[i] for i in baum.query(g,'intersects')]; hs=[(q.intersection(g),h,q.area) for q,h in hs]; hs=[q for q in hs if q[0].area>.02]
        # Grundmasse des Blocks: mittlere Höhe seiner kleinen Häuser (einzeln sind sie schmaler als die Düse)
        kl=sorted((h,q.area) for q,h,_ in hs if q.area<1.2) or [(4,1)]; su=np.cumsum([a for _,a in kl]); hm=min(kl[int(np.searchsorted(su,su[-1]/2))][0],14); basis=max(2.4,stufe(DACH+JE*hm)); E[art,basis].append(g)
        for q,h,ganz in hs:
            if q.area<1.2 or q.area<.6*ganz: continue
            z=stufe(DACH+JE*h); r=.3 if z<5 else .45; k=auf(q.buffer(.05),r)
            if k.is_empty: duenn+=1; continue
            for t in getattr(k,'geoms',[k]):
                br=2*t.area/t.length*2 if t.length else 0; y=min(z,stufe(DACH+7*br))      # nicht schlanker als 1:7
                if t.area>.9 and y>basis: E[art,y].append(t.intersection(g))
neu=[l for l in m['layers'] if l['m'] not in('block','block2','pink')]; st=sorted({z for _,z in E}); hoch=max(st)
for (a,z),g in sorted(E.items(),key=lambda e:e[0][1]):      # helle und dunklere Dächer im Wechsel, damit sich die Häuser in der Ansicht abheben
    neu.append(dict(m='block2' if a=='block' and st.index(z)%2 else a,h=z,p=ring(unary_union(g))))
m['layers']=neu; m['stats'].update(maxh=hoch,text=f'echte Höhen aus OpenStreetMap, {len(haus)} Häuser im Bild'); m['ueber']=round(JE/K,1)
json.dump(m,open(ziel,'w'),separators=(',',':')); print(len(neu),'Schichten',[(l['m'],l['h'],len(l['p'])) for l in neu],os.path.getsize(ziel)//1024,'KB, zu dünn:',duenn)
