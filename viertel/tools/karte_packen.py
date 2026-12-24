"""Packt die Kartendaten für das innere Hamburg neben die Seite, damit sie auch ohne Internetzugriff läuft (Claude-Artifact).
Quelle: OpenFreeMap (OpenMapTiles-Schema, © OpenStreetMap-Mitwirkende). Aufruf: python3 karte_packen.py ../karte
Braucht: pip install mapbox-vector-tile"""
import sys,os,math,json,base64,gzip,urllib.request
from concurrent.futures import ThreadPoolExecutor
import mapbox_vector_tile as mvt
ziel=sys.argv[1]; N=2**14; W,S,O,Nn=9.845,53.522,10.055,53.603
tx=lambda lo:(lo+180)/360*N
ty=lambda la:(1-math.asinh(math.tan(math.radians(la)))/math.pi)/2*N
lola=lambda x,y:(x/N*360-180,math.degrees(math.atan(math.sinh(math.pi*(1-2*y/N)))))
hol=lambda u:urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'city-frame-prototype/0.1'}),timeout=60).read()
url=json.loads(hol('https://tiles.openfreemap.org/planet'))['tiles'][0]
LAY={'building','landcover','landuse','park','transportation','transportation_name','water','place'}
def varint(b,i):
    r=s=0
    while True:
        c=b[i]; i+=1; r|=(c&127)<<s; s+=7
        if c<128: return r,i
def nur(d):   # nur die gebrauchten Ebenen behalten (auf Protobuf-Ebene, ohne neu zu kodieren)
    o=b''; i=0
    while i<len(d):
        a=i; k,i=varint(d,i); n,i=varint(d,i); q=d[i:i+n]; i+=n; j=0
        while j<len(q):
            t,j=varint(q,j)
            if t&7==0: _,j=varint(q,j)
            else:
                m,j=varint(q,j)
                if t>>3==1:
                    if q[j:j+m].decode() in LAY: o+=d[a:i]
                    break
                j+=m
    return o
def eins(xy):
    x,y=xy; d=hol(url.format(z=14,x=x,y=y)); d=gzip.decompress(d) if d[:2]==b'\x1f\x8b' else d
    d=nur(d); json.dump({'d':base64.b64encode(d).decode()},open(f'{ziel}/14_{x}_{y}.json','w')); return x,y,mvt.decode(d,default_options={'y_coord_down':True})
xy=[(x,y) for x in range(int(tx(W)),int(tx(O))+1) for y in range(int(ty(Nn)),int(ty(S))+1)]
with ThreadPoolExecutor(6) as p: T=list(p.map(eins,xy))
orte,str_=[],{}
for x,y,t in T:
    for f in t.get('place',{}).get('features',[]):
        c=f['geometry']['coordinates']; q=f['properties']
        if q.get('class') in('suburb','quarter') and q['name']!='Altona' and 0<=c[0]<4096 and 0<=c[1]<4096: orte.append((q['name'],x+c[0]/4096,y+c[1]/4096))
for x,y,t in T:
    for f in t.get('transportation_name',{}).get('features',[]):
        n=f['properties'].get('name'); g=f['geometry']
        if not n or f['properties'].get('class')=='rail': continue
        for l in ([g['coordinates']] if g['type']=='LineString' else g['coordinates'] if g['type']=='MultiLineString' else []):
            m=l[len(l)//2]; a,b=x+m[0]/4096,y+m[1]/4096; L=sum(math.dist(p,q) for p,q in zip(l,l[1:]))
            o=min(orte,key=lambda o:math.hypot(o[1]-a,o[2]-b))[0]; k=(n,o)
            if L>str_.get(k,(0,))[0]: str_[k]=(L,a,b)
idx=[[n,o,*[round(v,5) for v in lola(a,b)]] for (n,o),(L,a,b) in sorted(str_.items())]
with open(f'{ziel}/index.json','w') as f: f.write(json.dumps({'tiles':[f'{x}_{y}' for x,y in xy],'strassen':idx},ensure_ascii=False,separators=(',',':')).replace('],[','],\n['))
print(len(xy),'Kacheln',len(idx),'Straßen',sorted({o[0] for o in orte}))
