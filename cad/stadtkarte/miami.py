"""Miami Beach im Stil des Vorlagenbilds als Schichtenkarte für „City Frame Hamburg“ (Motiv „Miami Beach“).
Echte OSM-Daten (© OpenStreetMap-Mitwirkende, ODbL), vereinfacht zu Blöcken, Straßen, Grün, Strand und Wellen.
Aufruf: python3 miami.py osm-ordner schrift.woff2 ziel.json vorschau.png [vorlage.json]
Mit vorlage.json (aus vorlage.py) kommen Schriftzug, Palmenecke und Boot aus dem nachgezeichneten Vorbild."""
import sys, os, json, math
import xml.etree.ElementTree as ET
import numpy as np
from shapely.geometry import Polygon, MultiPolygon, LineString, Point, box
from shapely.ops import unary_union, polygonize, linemerge
from shapely.affinity import translate, scale as sc, rotate
from shapely.strtree import STRtree
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen

# Umgebungsvariable AUSSCHNITT=vorbild: gleiche Daten, aber gedreht und näher heran wie im Vorlagenbild (Land läuft unten hinaus)
VB=os.environ.get('AUSSCHNITT')=='vorbild'
PLATE=226.4; SIZE=4690.0 if VB else 6720.0; K=PLATE/SIZE; ZF=6720/SIZE            # mm je Meter
DREH=17.0 if VB else 0.0; SF=1.22 if VB else 1.0                                  # Drehung im Uhrzeigersinn, Straßenbreite
LAT0,LON0=25.7855,-80.1387
MX=111412.84*math.cos(math.radians(LAT0))-93.5*math.cos(3*math.radians(LAT0)); MY=111132.95-559.85*math.cos(2*math.radians(LAT0))
R=PLATE/2-0.02; BOX=box(-R,-R,R,R)
CD,SD=math.cos(math.radians(DREH)),math.sin(math.radians(DREH))
if VB: LAT0,LON0=25.7745,-80.1415                                                 # Bezugspunkt: 5th Street / Alton Road
AX,AY=((470-627)*PLATE/961,(622-960)*PLATE/961) if VB else (0,0)                  # dessen Platz im Bild (MacArthur Causeway)
def P(la,lo):
    x,y=(lo-LON0)*MX*K,(la-LAT0)*MY*K; return x*CD+y*SD+AX,-x*SD+y*CD+AY
osm,font,ziel=sys.argv[1:4]

# ---------- OSM lesen ----------
nodes,ways,rels={},{},{}
for f in sorted(os.listdir(osm)):
    for _,e in ET.iterparse(f'{osm}/{f}'):
        if e.tag=='node': nodes[e.get('id')]=P(float(e.get('lat')),float(e.get('lon'))); e.clear()
        elif e.tag in('way','relation'):
            t={x.get('k'):x.get('v') for x in e.findall('tag')}
            if e.tag=='way': ways[e.get('id')]=(t,[x.get('ref') for x in e.findall('nd')])
            elif t.get('type')=='multipolygon': rels[e.get('id')]=(t,[(m.get('ref'),m.get('role')) for m in e.findall('member') if m.get('type')=='way'])
            e.clear()
line=lambda w:[nodes[n] for n in ways[w][1] if n in nodes]
def poly(pred):
    o=[]
    for w,(t,n) in ways.items():
        if pred(t) and len(n)>3 and n[0]==n[-1]:
            c=line(w)
            if len(c)>3: o.append(Polygon(c).buffer(0))
    for t,m in rels.values():
        if not pred(t): continue
        L={r:[LineString(line(w)) for w,ro in m if w in ways and (ro=='inner')==(r=='in') and len(line(w))>1] for r in('out','in')}
        a=unary_union(list(polygonize(unary_union(L['out'])))) if L['out'] else None
        if a: o.append(a.difference(unary_union(list(polygonize(unary_union(L['in']))))) if L['in'] else a)
    return [p for p in o if p.intersects(BOX)]
def teile(g): return [p for p in getattr(g,'geoms',[g]) if p.geom_type=='Polygon' and not p.is_empty]
def glatt(g,mn=0.5,loch=0.3,tol=0.04):
    o=[]
    for p in teile(g.simplify(tol)):
        if p.area<mn: continue
        o.append(Polygon(p.exterior,[h for h in p.interiors if Polygon(h).area>loch]))
    return unary_union(o)
auf=lambda g,r:g.buffer(-r,join_style='mitre').buffer(r,join_style='mitre')   # Schmales weg
zu =lambda g,r:g.buffer(r,join_style='mitre').buffer(-r,join_style='mitre')   # Lücken zu

# ---------- Land und Wasser aus der Küstenlinie (Land liegt links) ----------
coast=[line(w) for w,(t,n) in ways.items() if t.get('natural')=='coastline']
faces=list(polygonize(unary_union([LineString(c) for c in coast if len(c)>1]+[BOX.exterior])))
faces=[f for f in faces if BOX.buffer(.01).contains(f.representative_point())]
tree=STRtree(faces); vote=np.zeros(len(faces))
for c in coast:
    for (x0,y0),(x1,y1) in zip(c,c[1:]):
        L=math.hypot(x1-x0,y1-y0)
        if L<1e-6: continue
        for s in(1,-1):
            q=Point((x0+x1)/2-(y1-y0)/L*.004*s,(y0+y1)/2+(x1-x0)/L*.004*s)
            for i in tree.query(q,'within'): vote[i]+=s*L
land=unary_union([f for f,v in zip(faces,vote) if v>0]).intersection(BOX)
teich=unary_union(poly(lambda t:t.get('natural')=='water' or t.get('waterway')=='riverbank'))
land=glatt(auf(zu(land.difference(teich),.12),.25),1.5,1.0)

# ---------- Strand und Wellen: Ostkante des Lands, weich, mit Schwung ----------
ys=np.arange(-R,R+.5,1.0); xo=[]
for y in ys:
    g=land.intersection(LineString([(-R,y),(R,y)])); xo.append(g.bounds[2] if not g.is_empty else np.nan)
xo=np.array(xo); sued=P(25.7650,-80.131)[1]; ok=(ys>sued)&~np.isnan(xo)
a,b=np.polyfit(ys[ok][:25],xo[ok][:25],1); xo=np.where(ok,xo,a*ys+b)
xo=np.convolve(np.pad(xo,6,'edge'),np.ones(13)/13,'valid')
# Sand und Flachwasser folgen der Küste: je Küstenpunkt ein Kreis, dessen Radius davon abhängt, wie offen er zum
# Atlantik liegt. So schmiegen sich die Bänder um South Pointe und Fisher Island und laufen zur Bucht hin aus.
from shapely.prepared import prep
masse=unary_union([p for p in teile(land) if p.area>20]); PM=prep(masse.buffer(-.05))
def offenheit(x,y):
    n=0; W=range(-75-int(DREH),56-int(DREH),10)
    for w in W:
        c,d=math.cos(math.radians(w)),math.sin(math.radians(w))
        n+=not PM.intersects(LineString([(x+c*.15,y+d*.15),(x+c*230,y+d*230)]))
    return n/len(W)
kueste=[]
for p in teile(masse):
    r=p.exterior; n=int(r.length/.8); q=[r.interpolate(i*r.length/n) for i in range(n)]
    o=np.array([0 if max(abs(u.x),abs(u.y))>R-.1 and u.x<0 else offenheit(u.x,u.y) for u in q])
    m=9; o=np.convolve(np.r_[o[-m:],o,o[:m]],np.ones(2*m+1)/(2*m+1),'valid')
    kueste+=[(u.x,u.y,v,i*.8) for i,(u,v) in enumerate(zip(q,o)) if v>.04 and not(VB and u.x<np.interp(u.y,ys,xo)-6)]   # im engen Ausschnitt nur die Atlantikseite
stufe=lambda v,a,b:(lambda t:t*t*(3-2*t))(min(1,max(0,(v-a)/(b-a))))
def band(d,amp,lam,ph,a,b,basis=0):
    k=[]
    for x,y,v,l in kueste:
        r=(d+amp*math.sin(l/lam*2*math.pi+ph)+amp*.45*math.sin(l/lam*4.7+ph*2))*stufe(v,a,b)+basis
        if r>.15: k.append(Point(x,y).buffer(r,quad_segs=10))
    g=unary_union(k); return g.buffer(1.5).buffer(-3).buffer(1.5).intersection(BOX)
beach=unary_union(poly(lambda t:t.get('natural')=='beach'))
sand=glatt(auf(unary_union([beach.intersection(band(5,0,1,0,.05,.3)),band(3.0,.4,34,1,.2,.6).difference(land.buffer(-.8))]).buffer(.5).buffer(-1).buffer(.5).intersection(BOX),.3),3)
offen=BOX.difference(land.buffer(.35)).difference(sand)
frei=lambda g:unary_union([p for p in teile(g) if p.intersects(sand.buffer(1))])
w2=frei(band(10.5,1.4,30,.6,.05,.75).intersection(offen)); w1=frei(band(19.5,2.1,42,2.2,.05,.8).intersection(offen)).difference(w2)
w2=glatt(w2,4); w1=glatt(w1,4)

# ---------- Straßen ----------
B={'motorway':1.5,'trunk':1.5,'primary':1.5,'secondary':1.3,'tertiary':1.1,'residential':.85,'unclassified':.85,'living_street':.85}
road,brueck=[],[]
for w,(t,n) in ways.items():
    h=t.get('highway','').replace('_link',''); 
    if h not in B or t.get('tunnel') in('yes','building_passage') or len(line(w))<2: continue
    g=LineString(line(w))
    if not g.intersects(BOX): continue
    b=SF*(.85 if '_link' in t['highway'] else B[h])
    road.append(g.buffer(b/2,cap_style='round',quad_segs=4))
road=zu(unary_union(road),.22); road=glatt(auf(road,.35),3,.9).intersection(BOX)
netz=road.difference(sand)
netz=glatt(netz,3,.9)
RAND=.42; FUGE=.3
sockel=unary_union([land,netz.buffer(RAND,join_style='mitre',mitre_limit=2)]).difference(sand).intersection(BOX)
sockel=glatt(auf(sockel,.3),2,.6)

# ---------- Grün und Häuserblöcke ----------
G={'leisure':{'park','golf_course','garden','nature_reserve','pitch'},'landuse':{'grass','recreation_ground','cemetery','forest'},'natural':{'wood','scrub','grassland'}}
park=unary_union(poly(lambda t:any(t.get(k) in v for k,v in G.items())))
innen=land.difference(sand).buffer(-RAND,join_style='mitre').difference(netz.buffer(FUGE,join_style='mitre'))
park=park.intersection(innen)
haus=[(p,t) for t,p in [(None,p) for p in poly(lambda t:'building' in t)]]
hs=[p for p,_ in haus if p.area>.02]
block=auf(zu(unary_union([p.minimum_rotated_rectangle.buffer(.1,join_style='mitre') for p in hs]),.32),.3).intersection(innen)
block=glatt(auf(block,.35),.8,.5,.09)
park=glatt(auf(park.difference(block.buffer(FUGE*.8,join_style='mitre')),.4),1.2,.4,.07)
# Rest der Grundstücke: große unbebaute Stücke werden Grün, kleine bleiben schwarze Fuge
rest=innen.difference(unary_union([block,park]).buffer(FUGE*.8,join_style='mitre'))
hafen=unary_union(poly(lambda t:t.get('landuse') in('industrial','port','harbour') or t.get('industrial')=='port')).buffer(1)
rest=glatt(auf(rest,.6),2.5,.4,.07)
park=unary_union([park,rest.difference(hafen)])
kai=teile(glatt(auf(rest.intersection(hafen),.4),1.5,.4,.07))
def deco(p):   # Art-Déco-Streifen: Ocean Drive bis Washington Ave, 5th bis 24th Street
    c=p.representative_point(); return P(25.7735,-80.132)[1]<c.y<P(25.8010,-80.126)[1] and -15.5*ZF<c.x-np.interp(c.y,ys,xo)<1
hell,dunkel,hoch,pink=[],[],[],[]
for i,p in enumerate(teile(block)):
    if deco(p): pink.append(p); continue
    z=int(abs(p.centroid.x*7.3+p.centroid.y*3.1))%5
    (hoch if z==0 else dunkel if z<3 else hell).append(p)

hell+=kai

# ---------- Bildteile: Schrift, Palmen, Boot, Steg, Ecke ----------
tt=TTFont(font); gs=tt.getGlyphSet(); cm=tt.getBestCmap(); UPM=tt['head'].unitsPerEm
def glyph(ch):
    pen=DecomposingRecordingPen(gs); gs[cm[ord(ch)]].draw(pen); r=[];cur=[]
    for op,a in pen.value:
        if op=='moveTo': cur=[a[0]]
        elif op=='lineTo': cur.append(a[0])
        elif op=='qCurveTo':
            q=list(a)
            if q[-1] is None:   # Kontur ohne Stützpunkt
                q=q[:-1]; m=((q[-1][0]+q[0][0])/2,(q[-1][1]+q[0][1])/2); cur=[m]; q.append(m)
            p0=cur[-1]
            for i in range(len(q)-1):
                c=q[i]; e=q[i+1] if i==len(q)-2 else ((q[i][0]+q[i+1][0])/2,(q[i][1]+q[i+1][1])/2)
                cur+=[((1-t)**2*p0[0]+2*t*(1-t)*c[0]+t*t*e[0],(1-t)**2*p0[1]+2*t*(1-t)*c[1]+t*t*e[1]) for t in(.25,.5,.75,1)]; p0=e
        elif op=='curveTo':
            p0=cur[-1]; c,d,e=a
            cur+=[tuple((1-t)**3*p0[k]+3*t*(1-t)**2*c[k]+3*t*t*(1-t)*d[k]+t**3*e[k] for k in(0,1)) for t in(.2,.4,.6,.8,1)]
        elif op in('closePath','endPath') and len(cur)>2: r.append(Polygon(cur).buffer(0))
    g=Polygon()
    for p in r: g=g.symmetric_difference(p)
    return g,gs[cm[ord(ch)]].width
def text(s,x,y,h,w=None,sp=0,fett=0,anker=0):
    """Schrift: x,y links unten, h Versalhöhe, w feste Breite; anker 1 = mittig"""
    g,cx=[],0
    for ch in s:
        if ch==' ': cx+=UPM*.25; continue
        a,b=glyph(ch); g.append(translate(a,cx,0)); cx+=b+sp*UPM
    g=unary_union(g); x0,y0,x1,y1=g.bounds; cap=glyph('H')[0].bounds[3]
    f=h/cap; fx=w/(x1-x0) if w else f
    g=sc(translate(g,-x0,0),fx,f,origin=(0,0)); g=translate(g,x-(anker*(x1-x0)*fx/2),y)
    return g.buffer(fett,join_style='mitre') if fett else g
def palme(x,y,h,r,neig=0,n=9,dreh=0):
    """Palme: Fuß x,y, Stammhöhe h, Wedellänge r, Neigung der Krone nach rechts"""
    t=np.linspace(0,1,14); mx=x+neig*t**1.7; my=y+h*t; b=r*(.085-.035*t)
    stamm=Polygon(list(zip(mx-b,my))+list(zip(mx+b,my))[::-1]).buffer(0)
    kx,ky=mx[-1],my[-1]; W=[stamm,Point(kx,ky).buffer(r*.11)]
    for i in range(n):
        a=math.radians(-28+236*i/(n-1)+dreh); s=np.linspace(0,1,15); l=r*(1 if i%2 else .88)
        px=kx+math.cos(a)*l*s; py=ky+math.sin(a)*l*s*.85-r*.42*s**2.1
        dx,dy=np.gradient(px),np.gradient(py); L=np.hypot(dx,dy); br=r*.15*np.sin(np.pi*np.clip(s*.93+.07,0,1))**.7
        zack=np.where(np.arange(15)%2,.45,1.0); o=list(zip(px-dy/L*br*.6,py+dx/L*br*.6)); u=list(zip(px+dy/L*br*zack,py-dx/L*br*zack))
        W.append(Polygon(o+u[::-1]).buffer(0))
    return unary_union(W)
px=lambda X,Y:((X-627)*PLATE/961,(622-Y)*PLATE/961)       # Bildpunkt der Vorlage → mm
art={}
# Logo: Sonne mit Palmen und Skyline, davor der Schriftzug
def logo():
    lx,ly=px(337,257); c=Point(4.6,-3.5); sonne=c.buffer(30,quad_segs=40).intersection(box(-40,-11,40,40))
    t1=text('miami',-34.5,-10.6,15.5,47,.0,.25); t2=text('beach',-24.8,-27.2,15.5,50.5,.0,.25)
    st=[]
    for y,x0,x1 in((17,-3,14),(13.2,8,27),(9,-16,2),(5.2,-22,-9),(2,20,33),(-2.5,14,24),(-6,26,34)):
        st.append(Polygon([(x0,y),(x0+(x1-x0)*.3,y+.8),(x1,y+.4),(x1-3,y-.6),(x0+4,y-.7)]))
    sky=[box(x,-11,x+b,h) for x,b,h in((12.5,3,-4.5),(16.2,4,-1.8),(17.4,1.5,-.2),(20.8,3.4,-5.5),(24.8,4.2,-3.4),(29.6,2.6,-6),(-7,3.6,7.5),(-2.8,3,5.6))]
    pal=[palme(-13.5,4,9.5,9.6,-1,9),palme(18.5,-10,24.5,13.2,2.2,9,4)]
    rahmen=c.buffer(31.1,quad_segs=40).intersection(box(-40,-12.1,40,40))
    schw=unary_union([t1.buffer(1.5,join_style='mitre',mitre_limit=2),t2.buffer(1.5,join_style='mitre',mitre_limit=2)])
    schw=zu(schw,1.2)
    boden=glatt(unary_union([rahmen,schw]),1,3)
    figur=unary_union([auf(unary_union(pal).buffer(.12),.2)]+sky).intersection(boden)
    schrift=unary_union([t1,t2]); 
    oben=unary_union([figur,schw]).difference(schrift.buffer(-.05))
    return [lx,ly],[('tinte',0,2.9,boden),('sonne',2.9,3.2,sonne.difference(oben)),('sonne2',3.2,3.4,auf(unary_union(st).intersection(sonne).difference(oben.buffer(.05)),.15)),
        ('tinte',2.9,3.5,oben),('creme',2.9,4.1,schrift)]
art['logo']=logo()
def ecke():
    cx,cy=px(1107,1107); cx=R; cy=-R   # Ursprung untere rechte Bildecke
    q=lambda X,Y:(px(X,Y)[0]-cx,px(X,Y)[1]-cy)
    H=[(820,1112),(842,1092),(872,1082),(893,1062),(925,1050),(950,1032),(985,1020),(1010,1003),(1040,990),(1070,972),(1112,962),(1112,1112)]
    huegel=Polygon([q(*a) for a in H]).buffer(1.2).buffer(-1.2)
    def pb(X,Y,X1,Y1,r,d=0): a,b=q(X,Y); c,e=q(X1,Y1); return palme(a,b,e-b,r,c-a,9,d)
    pal=[pb(866,1090,874,1030,9.2),pb(964,1040,953,1002,6.6,-4),pb(1024,1010,997,912,10.6,5),pb(1078,985,1067,862,11.4)]
    g=unary_union([huegel]+pal).intersection(box(-90,0,0,90)); g=glatt(auf(g.buffer(.1),.2),.3,.3,.03)
    km=1000*K; x1,y1=q(1052,1090); x0=x1-km; w=.8
    skala=[box(x0,y1-w/2,x1,y1+w/2)]+[box(x-w/2,y1,x+w/2,y1+2.2) for x in(x0+w/2,(x0+x1)/2,x1-w/2)]
    for s,x in(('0',x0),('0,5',(x0+x1)/2),('1,0 km',x1+1.0)): skala.append(text(s,x,y1+3.2,3.6,None,.03,.12,1))
    nx,ny=q(1064,1048); skala+=[Polygon([(nx+a*1.6,ny+9.4+b*4.2) for a,b in((-1,0),(-1,1),(-.45,1),(.45,.38),(.45,1),(1,1),(1,0),(.45,0),(-.45,.62),(-.45,0))]),Polygon([(nx,ny+8.2),(nx+3.4,ny),(nx,ny+2.1),(nx-3.4,ny)])]
    skala=unary_union(skala)
    return [cx,cy],[('tinte',0,1.6,g.difference(skala.buffer(-.05))),('creme',0,2.4,skala)]
art['ecke']=ecke()
def boot():
    r=lambda pts:rotate(Polygon(pts),39,origin=(0,0))
    s=np.linspace(0,1,14); yb=2.75*np.sqrt(np.clip(1-(1-s)**2.2,0,1)); xb=-8.2+13.6*s
    rumpf=Polygon(list(zip(xb,yb))+list(zip(xb,-yb))[::-1]).buffer(0); rumpf=rotate(rumpf,39,origin=(0,0))
    deck=rotate(Polygon(list(zip(-6.3+10.6*s,yb*.68))+list(zip(-6.3+10.6*s,-yb*.68))[::-1]),39,origin=(0,0)).buffer(0)
    glas=r([(-2.6,1.25),(-.7,1.6),(-.7,-1.6),(-2.6,-1.25)]); sitz=r([(1.6,1.3),(3.4,1.3),(3.4,-1.3),(1.6,-1.3)])
    gisch=[r([(5.9,2.3),(19,5.4),(12,2.2),(6.3,1.3)]),r([(6,.7),(23,.2),(6,-.6)]),r([(5.9,-2.3),(18,-5.2),(12,-2.1),(6.3,-1.3)])]
    kontur=rumpf.buffer(.5)
    return list(px(955,770)),[('schaum',0,.7,auf(unary_union(gisch).difference(kontur),.15)),('tinte',0,1.0,kontur.difference(rumpf.buffer(-.05))),
        ('creme',0,1.8,rumpf.difference(glas).difference(sitz)),('weiss',1.8,2.3,deck.difference(glas.buffer(.3)).difference(sitz.buffer(.3))),('tinte',0,1.5,unary_union([glas,sitz]))]
art['boot']=boot()
def steg():
    y=px(0,645)[1]; x=float(np.interp(y,ys,xo))-1.5; L=36
    lauf=[box(0,-1.0,L,1.0),box(L-7,-2.2,L+1,2.4)]; haus=box(L-5.6,-1.2,L-.6,1.6)
    pf=[box(i-.45,-2.3,i+.45,0) for i in range(12,L-7,5)]
    d=unary_union(lauf+pf)
    return [x,y],[('tinte',0,1.4,d.buffer(.45,join_style='mitre').difference(d.buffer(-.05))),('creme',0,2.0,d.difference(haus)),('tinte',0,2.2,haus.difference(haus.buffer(-.4,join_style='mitre'))),('weiss',0,2.9,haus.buffer(-.4,join_style='mitre'))]
art['steg']=steg()
def strandpalmen():
    x,y=px(745,850); x=float(np.interp(y,ys,xo))+1.6
    g=unary_union([palme(0,-5,13.5,5.6,2.4),palme(-.6,-5,7.5,4.2,-1.6)]).buffer(.1)
    return [x,y],[('tinte',0,2.0,glatt(auf(g,.2),.2,.2,.03))]
art['strandpalmen']=strandpalmen()

if len(sys.argv)>5:
    vb=json.load(open(sys.argv[5])); pg=lambda p:Polygon(np.array(p[0]).reshape(-1,2),[np.array(r).reshape(-1,2) for r in p[1:]]).buffer(0)
    ecke_vb=vb['art']['ecke']; pecke=vb['landmarks']['ecke']
    for k in('logo','ecke','boot'): art[k]=(vb['landmarks'][k],[(l['m'],l['z0'],l['z1'],unary_union([pg(p) for p in l['p']])) for l in vb['art'][k]])
if VB:   # Ecke: Silhouette aus dem Vorbild, aber Nordpfeil und Maßstabsbalken passend zu Drehung und Maßstab
    if len(sys.argv)>6: tt=TTFont(sys.argv[6]); gs=tt.getGlyphSet(); cm=tt.getBestCmap(); UPM=tt['head'].unitsPerEm
    c,L=art['ecke']; g=unary_union([q[3] for q in L]); g=unary_union([Polygon(p.exterior,[h for h in p.interiors if Polygon(h).area>1.5]) for p in teile(g.buffer(.1).buffer(-.1))])
    q=lambda X,Y:(px(X,Y)[0]-c[0],px(X,Y)[1]-c[1]); km=500*K; x1,y1=q(1058,1089); x0=x1-km; w=.8
    sk=[box(x0,y1-w/2,x1,y1+w/2)]+[box(x-w/2,y1,x+w/2,y1+2.2) for x in(x0+w/2,(x0+x1)/2,x1-w/2)]
    for t,x in(('0',x0),('0,25',(x0+x1)/2),('0,5 km',x1+1.6)): sk.append(text(t,x,y1+3.2,3.0,None,0,.1,1))
    nx,ny=q(1062,1018); n=[text('N',nx,ny+5.2,3.8,None,0,.15,1),Polygon([(nx,ny+4.4),(nx+3.2,ny-3.6),(nx,ny-1.7),(nx-3.2,ny-3.6)])]
    sk=unary_union(sk+[rotate(unary_union(n),-DREH,origin=(nx,ny))])
    art['ecke']=(c,[('tinte',0,1.6,g.difference(sk.buffer(-.05))),('creme',0,2.4,sk)])

# ---------- Ausgabe ----------
def ringe(g,mn=.05):
    o=[]
    for p in teile(g):
        if p.area<mn: continue
        o.append([[round(v,2) for q in list(r.coords)[:-1] for v in q] for r in [p.exterior,*p.interiors]])
    return o
lay=[('flach2',.3,w1),('flach1',.6,w2),('sand',.9,sand),('sockel',1.2,sockel),('park',1.8,park),
     ('block',2.0,unary_union(hell)),('block2',2.2,unary_union(dunkel)),('block',2.6,unary_union(hoch)),('pink',2.4,unary_union(pink)),('strasse',2.3,netz)]
belegt=unary_union([g for _,_,g in lay[:4]]).buffer(.02)
meer=glatt(BOX.difference(belegt),.6)
out=dict(plate=PLATE,scale=round(1000/K),mm_per_m=K,exag=1,size_m=round(SIZE),center=[LAT0,LON0],drehung=DREH,minfeat=.8,
  inside={k:True for k in art},landmarks={k:[round(v,2) for v in c] for k,(c,_) in art.items()},lmfoot={},
  water=ringe(meer),parks=[],roads=[],buildings=[],removed=[],
  layers=[dict(m=m,h=h,p=ringe(g)) for m,h,g in lay],
  art={k:[dict(m=m,z0=a,z1=b,p=ringe(g,.02)) for m,a,b,g in L] for k,(_,L) in art.items()},
  stats=dict(osm=len(hs),removed=0,maxh=2.6,blocks=len(teile(block))))
json.dump(out,open(ziel,'w'),separators=(',',':'))
print(os.path.getsize(ziel)//1024,'KB, Maßstab 1:',out['scale'],len(hs),'Gebäude →',len(teile(block)),'Blöcke; Land mm²',round(land.area))
if len(sys.argv)>4:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.path import Path; from matplotlib.patches import PathPatch
    F=dict(flach2='#13909f',flach1='#2fbfc0',sand='#f3cf82',sockel='#1c2024',park='#5fae35',block='#b9a99a',block2='#a99a8d',pink='#f0628c',strasse='#f7e6c8',tinte='#1c2024',creme='#fbeed3',sonne='#f77f93',sonne2='#fba79f',schaum='#bfe6e4',weiss='#ffffff')
    fig,ax=plt.subplots(figsize=(10,10)); ax.set_facecolor('#0b6d86')
    def z(g,c,o=(0,0)):
        for p in teile(g):
            v,k=[],[]
            for r in [p.exterior,*p.interiors]: q=np.array(r.coords)+o; v+=list(q); k+=[1]+[2]*(len(q)-2)+[79]
            ax.add_patch(PathPatch(Path(v,k),fc=c,lw=0))
    for m,_,g in lay: z(g,F[m])
    for c,L in art.values():
        for m,_,_,g in L: z(g,F[m],c)
    ax.set_xlim(-R,R); ax.set_ylim(-R,R); ax.set_aspect('equal'); ax.axis('off'); fig.savefig(sys.argv[4],dpi=100,bbox_inches='tight',pad_inches=0)
