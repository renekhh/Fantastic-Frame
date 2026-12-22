"""Lädt OSM-Rohdaten für einen Ausschnitt in 9 x 9 kleinen Kacheln (OSM-API, höchstens 2 Abrufe gleichzeitig).
Schon geladene Kacheln werden übersprungen, ein Abbruch kann also einfach neu gestartet werden.
Aufruf: python3 osm_laden.py S W N O zielordner"""
import sys, os, re, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
S,W,N,O=map(float,sys.argv[1:5]); out=sys.argv[5]; os.makedirs(out,exist_ok=True)
da=[tuple(map(float,f[:-4].split('_'))) for f in os.listdir(out) if f.endswith('.osm')]
def get(b):
    w,s,o,n=b; e=2e-5
    if any(x[0]<=w+e and x[1]<=s+e and x[2]>=o-e and x[3]>=n-e for x in da): return True
    url=f"https://api.openstreetmap.org/api/0.6/map?bbox={w:.5f},{s:.5f},{o:.5f},{n:.5f}"
    for v in range(4):
        try:
            d=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'city-relief-generator/1.0'}),timeout=12).read()
            if not d.rstrip().endswith(b'</osm>'): raise IOError('unvollständig')
            open(f"{out}/{w:.5f}_{s:.5f}_{o:.5f}_{n:.5f}.osm",'wb').write(d); return True
        except Exception as ex: print(b,ex,flush=True); time.sleep(3*(v+1))
    return False
K=9; T=[(W+(O-W)*j/K, S+(N-S)*i/K, W+(O-W)*(j+1)/K, S+(N-S)*(i+1)/K) for i in range(K) for j in range(K)]
with ThreadPoolExecutor(2) as p: r=list(p.map(get,T))
print(sum(r),'von',len(T),'Kacheln vorhanden'); sys.exit(0 if all(r) else 1)
