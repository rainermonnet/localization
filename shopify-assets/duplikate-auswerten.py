import csv,re,unicodedata,sys
from collections import defaultdict,Counter
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment
r=list(csv.DictReader(open(sys.argv[1],encoding='utf-8-sig'),delimiter=';'))
g=defaultdict(list)
for x in r: g[x['Gruppe']].append(x)
FLUFF=set("und mit aus fur fuer der die das von in kinder kind holz holzspielzeug spielzeug kaufen online ab jahre jahr handgefertigt handgefertigte handgefertigtes handarbeit naturholz natuerliche naturliche nachhaltige nachhaltiges kreativ set kinderzimmer the and ohg gmbh holzfigur holzfiguren verlag bio deutschland figur spielzeuge".split())
def norm(t,v):
    t=unicodedata.normalize('NFKD',t.lower().replace('ß','ss')); t=''.join(c for c in t if not unicodedata.combining(c))
    t=re.sub(r'\s[–|-]\s.*$','',t)       # SEO-Zusatz nach Gedankenstrich/Strich abschneiden
    t=re.sub(r'[^a-z0-9 ]+',' ',t)
    vk=re.sub(r'[^a-z0-9]','',(v or '').lower())
    return set(w for w in t.split() if w not in FLUFF and w.rstrip('s')!=vk.rstrip('s') and w not in ('ks','me','kisme','thienemann','esslinger','gerstenberg','oetinger','oettinger'))
SICHER={11,100,198,43,42,78,203,205,303,90,91,95,128,226,68,300,306,322,28,16,33,31,62,67}
PRUEFEN={55,199,44,296,222,223,224,225,309,323,58,93,213,214,346,348}
def bewerte(m):
    k=int(m[0]['Gruppe'])
    if k in SICHER:
        return 1,'Doppelt im Shop sichtbar (sehr wahrscheinlich)','eines behalten (mit Bestand/besserem Text), das andere archivieren, Bestand übertragen'
    if k in PRUEFEN:
        return 2,'Doppelt sichtbar? Prüfen: evtl. andere Größe/Ausgabe','wenn gleich: zusammenlegen; wenn verschieden: Größe/Ausgabe in den Titel'
    gr=' '.join(x['Grund'] for x in m)
    T=[norm(x['Produkt'],x['Hersteller']) for x in m]
    nact=sum(x['Status']=='ACTIVE' for x in m)
    paare=[(i,j) for i in range(len(m)) for j in range(i+1,len(m))]
    gleich=any(T[i]==T[j] or (T[i] and T[j] and (T[i]<=T[j] or T[j]<=T[i])) for i,j in paare)
    if ('gleiche EAN' in gr or 'gleiche SKU' in gr) and not gleich:
        return 3,'Datenfehler: gleiche EAN/Artikelnummer bei verschiedenen Produkten','EAN/SKU korrigieren (sonst falsche Zuordnung bei Google)'
    if not gleich:
        return 6,'Wohl kein Duplikat: Serie/Variante (Farbe, Größe, Modell)','nichts tun; ggf. Titel eindeutiger machen'
    if nact>=2:
        if 'gleiche EAN' in gr or 'gleiche SKU' in gr:
            return 3,'Datenfehler: gleiche EAN/Artikelnummer bei verschiedenen Produkten','EAN/SKU korrigieren (sonst falsche Zuordnung bei Google)'
        return 6,'Wohl kein Duplikat: Serie/Variante (Farbe, Größe, Modell)','nichts tun; ggf. Titel eindeutiger machen'
    if nact==1:
        return 4,'Aktiv + überflüssiger Entwurf','Entwurf archivieren (EAN/SKU vorher ins aktive Produkt übernehmen)'
    return 5,'Nur Entwürfe doppelt','einen Entwurf behalten, Rest archivieren'
rows=[]; cnt=Counter(); beispiele=defaultdict(list)
for k,m in g.items():
    prio,kat,tun=bewerte(m); cnt[(prio,kat)]+=1
    beispiele[prio].append(m)
    for x in m: rows.append((prio,kat,tun,int(k),x))
rows.sort(key=lambda t:(t[0],t[3]))
wb=Workbook(); ws=wb.active; ws.title='Duplikate'
kopf=['Priorität','Kategorie','Was tun','Gruppe','Vorschlag','Hersteller','Produkt','Status','Bestand','SKU','EAN','Preis','Angelegt','Grund (Skript)','Admin-Link','Shop-Link']
ws.append(kopf)
for c in ws[1]: c.font=Font(bold=True,color='FFFFFF'); c.fill=PatternFill('solid',fgColor='2F5A3C')
farbe={1:'F8D7D0',2:'FCE9C8',3:'FFF4C2',4:'E3EEF7',5:'E8F0E0',6:'EEEEEE'}
for prio,kat,tun,k,x in rows:
    ws.append([prio,kat,tun,k,x['Vorschlag'],x['Hersteller'],x['Produkt'],{'ACTIVE':'aktiv','DRAFT':'Entwurf','ARCHIVED':'archiviert'}.get(x['Status'],x['Status']),int(x['Bestand'] or 0),x['SKU'],x['EAN'],x['Preis'],x['Angelegt'],x['Grund'],x['Admin-Link'],x['Shop-Link']])
    for c in ws[ws.max_row]: c.fill=PatternFill('solid',fgColor=farbe[prio])
for col,w in zip('ABCDEFGHIJKLMNOP',[9,44,40,8,10,14,60,10,8,16,18,10,11,40,24,24]): ws.column_dimensions[col].width=w
ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
for row in ws.iter_rows(min_row=2):
    for c in (row[14],row[15]):
        if c.value: c.hyperlink=c.value; c.value='öffnen'; c.font=Font(color='0563C1',underline='single')
s=wb.create_sheet('Übersicht',0)
s.append(['Duplikat-Prüfung Zwergenladen','',''])
s['A1'].font=Font(bold=True,size=14)
s.append(['4.179 Produkte geprüft (aktiv, Entwurf, archiviert); 353 verdächtige Gruppen','',''])
s.append([])
s.append(['Priorität','Kategorie','Gruppen']); 
for c in s[4]: c.font=Font(bold=True)
for (p,k),n in sorted(cnt.items()): s.append([p,k,n])
s.column_dimensions['A'].width=10; s.column_dimensions['B'].width=70; s.column_dimensions['C'].width=10
wb.save(sys.argv[2])
for (p,k),n in sorted(cnt.items()): print(p,k,n)
import pickle; pickle.dump(beispiele,open('bsp.pkl','wb'))
