"""Ortsliste für die Städtevorschläge, weltweit, größte Orte zuerst (DE, AT, CH werden bevorzugt).
Quelle: GeoNames (CC BY 4.0), https://download.geonames.org/export/dump/ : cities500.zip für DE, AT, CH, cities15000.zip für den Rest,
alternateNamesV2.zip für deutsche und englische Namen, admin1CodesASCII.txt für Regionen.
Aufruf: python3 orte_packen.py ORDNER ../orte.json   (cities*.txt entpackt, alternateNamesV2.zip als alt.zip, admin1.txt)
Zeile: [Name, Land, Region (weltweit nur bei Namensgleichheit), Breite, Länge, weitere Namen mit | getrennt]"""
import sys,csv,json,io,zipfile,collections
DE={'01':'Baden-Württemberg','02':'Bayern','03':'Bremen','04':'Hamburg','05':'Hessen','06':'Niedersachsen','07':'Nordrhein-Westfalen','08':'Rheinland-Pfalz','09':'Saarland','10':'Schleswig-Holstein','11':'Brandenburg','12':'Mecklenburg-Vorpommern','13':'Sachsen','14':'Sachsen-Anhalt','15':'Thüringen','16':'Berlin'}
AT={'01':'Burgenland','02':'Kärnten','03':'Niederösterreich','04':'Oberösterreich','05':'Salzburg','06':'Steiermark','07':'Tirol','08':'Vorarlberg','09':'Wien'}
N={'Munich':'München','Nuremberg':'Nürnberg','Vienna':'Wien','Geneva':'Genève','Sankt Gallen':'St. Gallen','Hanau am Main':'Hanau','Marburg an der Lahn':'Marburg','Cologne':'Köln','Hanover':'Hannover'}
DACH=('DE','AT','CH'); D=sys.argv[1]
lies=lambda f:[r for r in csv.reader(open(D+'/'+f,encoding='utf8'),delimiter='\t',quoting=3) if r[7] not in('PPLX','PPLH','PPLW','PPLQ')]
o,da=[],set()
for r in sorted((r for r in lies('cities500.txt') if r[8] in DACH),key=lambda r:-int(r[14])):
    n=N.get(r[1],r[1]); l=r[8]; b={'DE':DE,'AT':AT}.get(l,{}).get(r[10],r[10]); k=(n,l,b)
    if k in da: continue
    da.add(k); o.append((int(r[14])*5,[n,l,b,round(float(r[4]),4),round(float(r[5]),4)]))
W=[r for r in lies('cities15000.txt') if r[8] not in DACH]; ids={r[0] for r in W}; de,en,alle={},{},collections.defaultdict(set)
for z in io.TextIOWrapper(zipfile.ZipFile(D+'/alt.zip').open('alternateNamesV2.txt'),encoding='utf8'):
    p=z.rstrip('\n').split('\t')
    if p[2] in('de','en') and p[1] in ids and len(p[3])<40:
        if p[2]=='de': alle[p[1]].add(p[3])
        if p[6]=='1' or p[7].strip()=='1': continue
        d=de if p[2]=='de' else en; w=p[4]=='1'
        if p[1] not in d or w>d[p[1]][0]: d[p[1]]=(w,p[3])
        if p[2]=='de': alle[p[1]].add(p[3])
# im Osten Europas tragen kleinere Städte ihren heutigen Namen, der deutsche findet sie trotzdem
OST={'PL','CZ','SK','RU','LT','LV','EE','HU','RO','SI','HR','RS','UA','BY','BA','MD'}
FEST={'New York City':'New York','Beijing':'Peking','Mexico City':'Mexiko-Stadt'}
latein=lambda t:all(ord(c)<0x250 or 0x1e00<=ord(c)<0x1f00 or ord(c) in(0x2019,0x2bb,0x2bc) for c in t)
def name(r):
    if r[1] in FEST: return FEST[r[1]]
    if r[0] in de and latein(de[r[0]][1]) and not(r[8] in OST and int(r[14])<5e5): return de[r[0]][1]
    return r[1]
zahl=collections.Counter((name(r),r[8]) for r in W); reg=dict(z.split('\t')[:2] for z in open(D+'/admin1.txt',encoding='utf8'))
for r in sorted(W,key=lambda r:-int(r[14])):
    n=name(r); b=reg.get(r[8]+'.'+r[10],'') if zahl[n,r[8]]>1 else ''; k=(n,r[8],b)
    if k in da: continue
    da.add(k); a={r[1],en.get(r[0],(0,n))[1],*alle[r[0]]}-{n}; z=[n,r[8],b,round(float(r[4]),3),round(float(r[5]),3)]
    if a: z.append('|'.join(sorted(a)))
    o.append((int(r[14]),z))
o=[z for _,z in sorted(o,key=lambda x:-x[0])]
open(sys.argv[2],'w').write(json.dumps(o,ensure_ascii=False,separators=(',',':')).replace('],[','],\n[')); print(len(o))
