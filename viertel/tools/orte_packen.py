"""Ortsliste für die Städtevorschläge: Deutschland, Österreich, Schweiz, nach Einwohnerzahl sortiert.
Quelle: GeoNames cities500 (CC BY 4.0), https://download.geonames.org/export/dump/cities500.zip
Aufruf: python3 orte_packen.py cities500.txt ../orte.json   Zeile: [Name, Land, Bundesland oder Kanton, Breite, Länge]"""
import sys,csv,json
DE={'01':'Baden-Württemberg','02':'Bayern','03':'Bremen','04':'Hamburg','05':'Hessen','06':'Niedersachsen','07':'Nordrhein-Westfalen','08':'Rheinland-Pfalz','09':'Saarland','10':'Schleswig-Holstein','11':'Brandenburg','12':'Mecklenburg-Vorpommern','13':'Sachsen','14':'Sachsen-Anhalt','15':'Thüringen','16':'Berlin'}
AT={'01':'Burgenland','02':'Kärnten','03':'Niederösterreich','04':'Oberösterreich','05':'Salzburg','06':'Steiermark','07':'Tirol','08':'Vorarlberg','09':'Wien'}
N={'Munich':'München','Nuremberg':'Nürnberg','Vienna':'Wien','Geneva':'Genève','Sankt Gallen':'St. Gallen','Hanau am Main':'Hanau','Marburg an der Lahn':'Marburg','Cologne':'Köln','Hanover':'Hannover'}
o,da=[],set()
for r in sorted((r for r in csv.reader(open(sys.argv[1],encoding='utf8'),delimiter='\t',quoting=3) if r[8] in('DE','AT','CH') and r[7] not in('PPLX','PPLH','PPLW')),key=lambda r:-int(r[14])):
    n=N.get(r[1],r[1]); l=r[8]; b={'DE':DE,'AT':AT}.get(l,{}).get(r[10],r[10]); k=(n,l,b)
    if k in da: continue
    da.add(k); o.append([n,l,b,round(float(r[4]),4),round(float(r[5]),4)])
open(sys.argv[2],'w').write(json.dumps(o,ensure_ascii=False,separators=(',',':')).replace('],[','],\n[')); print(len(o))
