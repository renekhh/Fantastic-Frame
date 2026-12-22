"""Zeichnet das Vorlagenbild (Miami Beach im Rahmen) als Schichtenkarte nach: gleicher Ausschnitt, gleiche Formen, gleiche Schrift.
Aufruf: python3 vorlage.py vorlage.png ziel.json vorschau.png"""
import sys, os, json
import cv2, numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
bild,ziel,vor=sys.argv[1:4]
X0,X1,Y0,Y1=147,1107,137,1107; Z=3; PLATE=226.4; R=PLATE/2-.02
im=cv2.imread(bild)[Y0:Y1,X0:X1,:3]
im=cv2.bilateralFilter(im,5,28,3)
im=cv2.resize(im,None,fx=Z,fy=Z,interpolation=cv2.INTER_CUBIC); hh,ww=im.shape[:2]
MX=PLATE/ww; MY=PLATE/hh
hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV); H,Sa,V=[hsv[:,:,i].astype(int) for i in range(3)]
N=['meer','flach2','flach1','sand','sockel','park','block','pink','strasse']; I={n:i for i,n in enumerate(N)}
L=np.full((hh,ww),I['block'],np.uint8)
teal=(H>=78)&(H<=112)&(Sa>85)
gruen=(H>=28)&(H<78)&(Sa>85)
Vm=cv2.medianBlur(im.max(2),13).astype(int); L[(Vm>=233)&(V>=212)&(Sa<88)]=I['strasse']; L[(V>=200)&(Sa>=88)&(H>=12)&(H<28)]=I['sand']
L[((H>=165)|(H<=7))&(Sa>62)&(V>125)]=I['pink']
L[gruen&(V>50)]=I['park']; L[teal]=I['meer']
L[(V<72)&~(teal&(V>42)&(Sa>150))&~(gruen&(V>58))]=I['sockel']
L[(V<105)&(Sa<85)]=I['sockel']
L[teal&(H<93)&(V>158)]=I['flach1']
px=lambda x,y:(int((x-X0)*Z),int((y-Y0)*Z))
def fl(pts): m=np.zeros((hh,ww),np.uint8); cv2.fillPoly(m,[np.array([px(*p) for p in pts],np.int32)],1); return m.astype(bool)
r_=lambda a,b,c,d:fl([(a,b),(c,b),(c,d),(a,d)])
osten=fl([(1062,130),(1110,130),(1110,1110),(600,1110),(700,900),(790,700),(840,560),(960,330)])
L[(L==I['flach1'])&~osten]=I['meer']
K=lambda r:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1))
def putzen(L,r=3,kl=60):
    """Übergangspixel und Krümel entfernen: nur feste Kerne behalten, Rest bekommt die nächste feste Farbe"""
    fest=np.zeros_like(L)
    for i in range(len(N)):
        m=cv2.morphologyEx((L==i).astype(np.uint8),cv2.MORPH_OPEN,K(r if N[i] in('block','sand','flach1','flach2') else 2))
        n,lab,st,_=cv2.connectedComponentsWithStats(m); gut=st[:,4]>kl*Z; gut[0]=False; fest[gut[lab]]=i+1
    _,lab=cv2.distanceTransformWithLabels((fest==0).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
    t=np.zeros(lab.max()+1,np.uint8); t[lab[fest>0]]=fest[fest>0]; return t[lab]-1
L=putzen(L)
n,lab,st,_=cv2.connectedComponentsWithStats(((L==I['strasse'])|(L==I['block'])).astype(np.uint8),connectivity=4)   # je Fläche entscheiden: Haus oder Straße
cnt=np.bincount(lab.ravel()); an=np.bincount(lab.ravel(),weights=(L==I['strasse']).ravel())/np.maximum(cnt,1)
klein=(cnt<1500*Z*Z)&(np.arange(n)>0); L[(klein&(an<.55))[lab]]=I['block']; L[(klein&(an>=.55))[lab]]=I['strasse']
m=cv2.morphologyEx((L==I['strasse']).astype(np.uint8),cv2.MORPH_CLOSE,K(5))>0; L[m&(L==I['block'])]=I['strasse']; L=putzen(L); roh=L.copy()
m=r_(985,137,1107,175); L[m&((L==I['block'])|(L==I['strasse']))&(np.indices((hh,ww))[1]>px(1008,0)[0])]=I['sand']   # Rahmenschatten auf dem Strand
# ---------- Bildteile herauslösen ----------
wasser=lambda l:(l==I['meer'])|(l==I['flach1'])|(l==I['flach2'])
disc=np.zeros((hh,ww),np.uint8); cv2.circle(disc,px(146+412/2,137+276/2),int(137*Z),1,-1); disc=disc.astype(bool); disc[int(186*Z):]=False
m_logo=disc|r_(187,228,398,303)|r_(227,290,452,374)|r_(440,180,476,205)
s_logo=m_logo&~wasser(L)&~(L==I['park'])
n,lab,st,_=cv2.connectedComponentsWithStats(s_logo.astype(np.uint8)); s_logo=lab==1+np.argmax(st[1:,4])
m_ecke=fl([(812,1110),(832,1000),(920,960),(940,880),(1012,825),(1110,825),(1110,1110)]); s_ecke=m_ecke&~wasser(L)
m_boot=r_(915,712,1052,802); m_steg=r_(797,615,960,666); m_palm=fl([(724,840),(745,795),(785,795),(785,850),(752,882),(735,880)])
s_steg=m_steg&((L==I['strasse'])|(L==I['sockel'])|(L==I['block']))
s_palm=m_palm&(L==I['sockel'])
s_boot=m_boot&~wasser(L)
# Untergrund unter den Bildteilen auffüllen
B=L.copy(); B[cv2.dilate(s_logo.astype(np.uint8),K(5))>0]=I['meer']; B[m_ecke]=I['meer']; B[m_boot]=I['meer']; B[m_palm]=I['sand']
a,b=px(0,612)[1],px(0,669)[1]; x=px(797,0)[0]; mid=(a+b)//2; B[a:mid,x:]=B[a,x:]; B[mid:b,x:]=B[b,x:]
# zweite Welle: Grenze zum tiefen Atlantik (im Bild nur zart), Punkte aus der Vorlage
W1=[(1092,130),(1091,165),(1085,190),(1072,215),(1050,237),(1038,255),(1031,285),(1036,325),(1030,345),(1010,375),(998,402),(980,430),(974,455),(975,478),(956,500),(932,525),(927,550),(928,575),(917,593),(897,615),(890,645),(888,672),(887,690),(871,715),(872,732),(858,765),(857,795),(830,830),(827,865),(812,900),(795,925),(783,950),(765,985),(752,1015),(748,1050),(728,1080),(717,1112)]
W=[(1112,245),(1090,268),(1076,283),(1068,305),(1065,340),(1063,380),(1046,405),(1021,425),(1012,450),(1015,480),(1021,505),(1010,530),(985,550),(971,575),(970,605),(955,635),(925,660),(888,690)]
def ausgabe(m,mn=.35,tol=.045,auf=.0,loch=.25):
    c,h=cv2.findContours(m.astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); o=[]
    if h is None: return Polygon()
    for i,k in enumerate(c):
        if h[0][i][3]>=0 or len(k)<4: continue
        f=lambda q:np.c_[(q[:,0,0]+.5)*MX-PLATE/2,PLATE/2-(q[:,0,1]+.5)*MY]
        g=Polygon(f(k)).buffer(.5*MX,join_style='mitre'); j=h[0][i][2]; lo=[]
        while j>=0:
            if len(c[j])>3: lo.append(Polygon(f(c[j])).buffer(-.5*MX,join_style='mitre'))
            j=h[0][j][0]
        g=g.difference(unary_union(lo)) if lo else g
        o.append(g)
    g=unary_union(o).buffer(.09).buffer(-.18).buffer(.09).simplify(tol)
    if auf: g=g.buffer(-auf).buffer(auf).simplify(tol)
    q=[Polygon(p.exterior,[r for r in p.interiors if Polygon(r).area>loch]) for p in getattr(g,'geoms',[g]) if p.geom_type=='Polygon' and p.area>mn]
    return unary_union(q).intersection(box(-R,-R,R,R))
T=lambda n:B==I[n]
landmaske=~wasser(B)&~T('sand')
sand=ausgabe(cv2.morphologyEx(T('sand').astype(np.uint8),cv2.MORPH_OPEN,K(5)),15,.05)
sockel=ausgabe(cv2.morphologyEx(landmaske.astype(np.uint8),cv2.MORPH_OPEN,K(5)),2,.05).difference(sand)
def kurve(w):   # weiche Kurve durch die Punkte
    o=[]
    for i in range(len(w)-1):
        p0,p1,p2,p3=[np.array(w[max(0,min(len(w)-1,k))],float) for k in(i-1,i,i+1,i+2)]
        for t in np.arange(0,1,.125): o.append(.5*(2*p1+(p2-p0)*t+(2*p0-5*p1+4*p2-p3)*t*t+(3*p1-p0-3*p2+p3)*t**3))
    return o+[np.array(w[-1],float)]
mm=lambda p:((p[0]-X0)*PLATE/(X1-X0)-PLATE/2,PLATE/2-(p[1]-Y0)*PLATE/(Y1-Y0)); welle=kurve(W); feld=box(-R,-R,R,R)
gr=lambda g,mn:unary_union([p for p in getattr(g,'geoms',[g]) if p.geom_type=='Polygon' and p.area>mn])
west=Polygon([mm(p) for p in[(1040,120),(960,330),(800,600),(690,850),(620,1120),(1112,1120),(1112,120)]])   # nur Atlantikseite
flach1=gr(Polygon([mm(p) for p in kurve(W1)]+[mm((600,1112)),mm((600,130))]).buffer(0).intersection(west).intersection(feld).difference(unary_union([sand,sockel]).buffer(.03)),20)
flach2=gr(Polygon([mm(p) for p in welle]+[mm((880,690)),mm((880,500)),mm((1000,120)),mm((1112,120))]).buffer(0).intersection(feld).difference(unary_union([flach1,sand,sockel]).buffer(.03)),20)
lay=[('flach2',.3,flach2),('flach1',.6,flach1.difference(sand)),('sand',.9,sand),('sockel',1.2,sockel)]
strasse=ausgabe(T('strasse')&landmaske,.5); park=ausgabe(T('park'),.6,.05,.12); block=ausgabe(T('block')&landmaske,.4,.05,.15); pink=ausgabe(T('pink'),.4,.05,.15)
lay+=[('park',1.8,park),('block',2.0,block),('pink',2.2,pink),('strasse',2.4,strasse)]
# ---------- Bildteile als Schichten ----------
def teil(m,L_):
    ys,xs=np.nonzero(m); c=[(xs.min()+xs.max())/2*MX-PLATE/2,PLATE/2-(ys.min()+ys.max())/2*MY]
    from shapely.affinity import translate
    return [round(v,2) for v in c],[(k,a,b,translate(g,-c[0],-c[1])) for k,a,b,g in L_ if not g.is_empty]
C=lambda n,s:(roh==I[n])&s
art={}
fuell=lambda m:cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,K(6))>0
schrift=ausgabe(C('strasse',s_logo)&(r_(187,228,398,300)|r_(227,290,452,374)),.5,.035)
sil=ausgabe(fuell(s_logo),5,.05,0,4)
rot=C('pink',s_logo)|C('sand',s_logo)|C('block',s_logo)|(C('strasse',s_logo)&(np.indices((hh,ww))[0]<px(0,226)[1]))
sonne=ausgabe(rot,.6,.04); hell=cv2.GaussianBlur(im,(0,0),4)[:,:,1]>152
streif=ausgabe(rot&hell&(cv2.erode(rot.astype(np.uint8),K(6))>0),1.2,.06,.2).intersection(sonne)
art['logo']=teil(s_logo,[('tinte',0,2.9,sil),('sonne',2.9,3.2,sonne),('sonne2',3.2,3.4,streif),('tinte',2.9,3.5,sil.difference(sonne.buffer(.01)).difference(schrift.buffer(-.05))),('creme',2.9,4.1,schrift)])
hellE=ausgabe(((V>150)&(Sa<110))&m_ecke,.12,.03,0,.04); eck=ausgabe(fuell(s_ecke)|C('sockel',m_ecke),1.5,.045,0,.3)
eck=unary_union([eck,ausgabe(r_(905,960,1095,1098)&fl([(870,1110),(1000,1000),(1035,960),(1110,960),(1110,1110)]),1)])
art['ecke']=teil(s_ecke,[('tinte',0,1.6,eck.difference(hellE.buffer(-.05))),('creme',0,2.4,hellE)])
schaum=((V>205)&(Sa<120))&fl([(975,745),(1000,712),(1052,712),(1052,775),(985,800),(972,785)]); rumpf=fl([(918,800),(930,770),(955,740),(985,740),(992,752),(985,770),(945,800)])
bc=ausgabe((V>165)&(Sa<95)&rumpf,.3,.03); bs=ausgabe(((V<95)&(Sa<150))&rumpf,.2,.03)
huelle=unary_union([bc,bs]).buffer(.35).buffer(-.2); fl_=lambda g:unary_union([Polygon(p.exterior) for p in getattr(g,'geoms',[g])])
huelle=fl_(huelle)
sch=ausgabe(schaum&~rumpf,.3,.03).difference(huelle)
art['boot']=teil(m_boot,[('schaum',0,.7,sch),('tinte',0,1.4,huelle.difference(bc.buffer(-.04))),('creme',0,2.0,bc)])
sc=ausgabe(C('strasse',m_steg)|C('block',m_steg),.4,.04); sh=fl_(unary_union([ausgabe(s_steg,.4,.04),sc.buffer(.3,join_style='mitre')]))
art['steg']=teil(s_steg,[('tinte',0,1.4,sh.difference(sc.buffer(-.04))),('creme',0,2.2,sc)])
art['strandpalmen']=teil(s_palm,[('tinte',0,2.0,ausgabe(((V<110)&m_palm),.3,.035))])
# ---------- Ausgabe ----------
def ringe(g,mn=.03):
    return [[[round(v,2) for q in list(r.coords)[:-1] for v in q] for r in [p.exterior,*p.interiors]] for p in getattr(g,'geoms',[g]) if p.geom_type=='Polygon' and p.area>mn]
K_=PLATE/6720; n=sum(len(getattr(g,'geoms',[g])) for g in(block,pink))
meer=box(-R,-R,R,R).difference(unary_union([g for _,_,g in lay[:4]]).buffer(.02))
out=dict(plate=PLATE,scale=29682,mm_per_m=K_,exag=1,size_m=6720,center=[25.7855,-80.1387],minfeat=.8,inside={k:True for k in art},landmarks={k:c for k,(c,_) in art.items()},lmfoot={},
 water=ringe(meer,.6),parks=[],roads=[],buildings=[],removed=[],layers=[dict(m=m,h=h,p=ringe(g)) for m,h,g in lay],
 art={k:[dict(m=m,z0=a,z1=b,p=ringe(g,.02)) for m,a,b,g in l] for k,(_,l) in art.items()},
 stats=dict(osm=n,removed=0,maxh=2.4,blocks=n,text=f'{n} Häuserblöcke, aus dem Vorbild nachgezeichnet'))
json.dump(out,open(ziel,'w'),separators=(',',':'),ensure_ascii=False); print(os.path.getsize(ziel)//1024,'KB',n,'Blöcke')
F={}
for k in N:
    m=cv2.erode((roh==I[k]).astype(np.uint8),K(4))>0; m&=~(s_logo|m_ecke|m_boot); F[k]='#%02x%02x%02x'%tuple(int(v) for v in np.median(im[m],0)[::-1]) if m.any() else '#13909f'
m=osten&(roh==I['meer'])&~m_ecke&~m_boot; f2m=np.zeros((hh,ww),np.uint8); cv2.fillPoly(f2m,[np.array([px(*p) for p in welle]+[px(880,690),px(1000,137),px(1107,137)],np.int32)],1)
for k,q in(('flach2',m&(f2m>0)&(roh==I['meer'])),('tief_ost',m&(f2m==0)),('sonne',cv2.erode(C('pink',s_logo).astype(np.uint8),K(4))>0),('creme',cv2.erode(C('strasse',s_logo).astype(np.uint8),K(6))>0),('tinte',cv2.erode(C('sockel',m_ecke).astype(np.uint8),K(8))>0)): F[k]='#%02x%02x%02x'%tuple(int(v) for v in np.median(im[q],0)[::-1])
print(F)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib.path import Path; from matplotlib.patches import PathPatch
F.update(flach2='#1f98a0',sonne2='#fbab9f',schaum='#d8efe8',weiss='#ffffff'); fig,ax=plt.subplots(figsize=(10,10))
def z(rs,c,o=(0,0)):
    for r in rs:
        v,k=[],[]
        for q in r: q=np.array(q).reshape(-1,2)+o; v+=list(q)+[q[0]]; k+=[1]+[2]*(len(q)-1)+[79]
        ax.add_patch(PathPatch(Path(v,k),fc=c,lw=0))
z([[[-R,-R,R,-R,R,R,-R,R]]],F['meer'])
for l in out['layers']: z(l['p'],F[l['m']])
for k,l in out['art'].items():
    for q in l: z(q['p'],F[q['m']],out['landmarks'][k])
ax.set_xlim(-R,R); ax.set_ylim(-R,R); ax.set_aspect('equal'); ax.axis('off'); fig.savefig(vor,dpi=100,bbox_inches='tight',pad_inches=0)
