"""Independent pin change list relative to unmodified complete active harness article."""
from pathlib import Path
import csv,sys,xml.etree.ElementTree as ET
R=Path.cwd();sys.path.insert(0,str(R/'manufacturing/size25'));from population import pins
p={(r['assembled_ref'],r['pad']):r['assembled_pcb_net'] for r in pins(R/'hardware/size25-six/tidyboard.kicad_pcb')};assert len(p)==1054
C='CC_BIAS';V='+5V';G='GND';F='CC_BIAS_FB'
for r,i in [('U530','4'),('U22','30'),('C602','1'),('R48','1'),('R601','1'),('R602','1')]:assert p[r,i]==V;p[r,i]=C
for i,n in enumerate([V,G,V,V,'unconnected-(U508-PG-Pad5)',F,C,V,'unconnected-(U508-SW-Pad9)'],1):p['U508',str(i)]=n
for r,h,l in [('C508',V,G),('C509',C,G),('C546',C,G),('C547',C,G),('R508',C,F),('R509',F,G)]:assert (r,'1') not in p;p[r,'1']=h;p[r,'2']=l
xml,out=sys.argv[1:];ex={(z.get('ref'),z.get('pin')):net.get('name').replace('/','{slash}') if net.get('name').startswith('unconnected-(') else net.get('name') for net in ET.parse(xml).findall('./nets/net') for z in net};assert p==ex,(p.items()-ex.items(),ex.items()-p.items());w=csv.writer(open(out,'w'));w.writerow(['assembled_ref','pad','assembled_pcb_net']);w.writerows([*key,v]for key,v in sorted(p.items()));print(len(p),'identities',len(set(p.values())),'nets')
