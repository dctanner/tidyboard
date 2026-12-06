"""Pin delta derived from the frozen assembly, independent of candidate XML and X2."""
from pathlib import Path
import csv,sys,xml.etree.ElementTree as ET
D=Path(__file__).resolve().parent;R=D.parents[1];sys.path.insert(0,str(R/'manufacturing/size25'));from population import pins
base=R/'hardware/size25-six/tidyboard.kicad_pcb';p={(r['assembled_ref'],r['pad']):r['assembled_pcb_net'] for r in pins(base)};assert len(p)==1054 and ('F201','1') not in p
for k in list(p):
 if k[0] in ('U500','R500','C500','C501'):del p[k]
P='+5V';G='GND';I='BUCK_VIN';SP='SYS_SENSE_P';SN='SYS_SENSE_N';FB='SYS_FB';F='SYS_FSEL';M='SYS_MSEL';chip=[P,FB,SN,G,None,I,I,G,G,None,None,G,G,I,I,None,None,F,M,P,G,G,I,G,G];nc={5:'BP5',10:'SW',11:'BOOT',16:'EN',17:'PG'}
for i,v in enumerate(chip,1):p['U500',str(i)]=v or f'unconnected-(U500-{nc[i]}-Pad{i})'
for i,net in enumerate((I,P,I,P,I,I)):p['C'+str(500+i),'1']=net;p['C'+str(500+i),'2']=G
for i,(pos,neg) in enumerate([(SP,FB),(FB,SN),(F,G),(M,G),(P,SP),(SN,G),(P,SP),(G,SN)]):p['R'+str(500+i),'1']=pos;p['R'+str(500+i),'2']=neg
VC='SS_CABLE_SUPPLY';VF='SS_BOOST_FB'
for r,z in [('U22','30'),('C602','1'),('R48','1'),('R601','1'),('R602','1')]:assert p[r,z]==P;p[r,z]=VC
for i,n in enumerate([P,G,P,P,'unconnected-(U508-PG-Pad5)',VF,VC,P,'unconnected-(U508-SW-Pad9)'],1):p['U508',str(i)]=n
for r,h,l in [('C508',P,G),('C509',VC,G),('R508',VC,VF),('R509',VF,G)]:p[r,'1']=h;p[r,'2']=l
xml,out=sys.argv[1:];ex={(z.get('ref'),z.get('pin')):net.get('name').replace('/','{slash}') if net.get('name').startswith('unconnected-(') else net.get('name') for net in ET.parse(xml).findall('./nets/net') for z in net};assert p==ex,(p.items()-ex.items(),ex.items()-p.items());w=csv.writer(open(out,'w'));w.writerow(['assembled_ref','pad','assembled_pcb_net']);w.writerows([*key,v]for key,v in sorted(p.items()));print(len(p),'identities',len(set(p.values())),'nets')
