#!/usr/bin/env python3
"""Read-only native connectivity, source copper and Type-C orientation audit. KiCad 10 required.
Optional --evidence DIR emits reproducible TSVs and gzipped native reports. No board writes.
"""
import argparse, collections, csv, gzip, json, os, re, subprocess, tempfile, xml.etree.ElementTree as ET
from pathlib import Path
import pcbnew as k
ap=argparse.ArgumentParser();ap.add_argument('--evidence',type=Path);opt=ap.parse_args();D=Path(__file__).resolve().parent;root=D.parents[1];src=root/'vendor/argo-v2/KiCad';ev=opt.evidence
if ev:ev.mkdir(parents=True,exist_ok=True)
def table(name,head,rows):
 if not ev:return
 with (ev/name).open('w',newline='') as f:
  w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(head);w.writerows(rows)
with tempfile.TemporaryDirectory(dir=os.getenv('TMPDIR','/var/tmp')) as tmp:
 tmp=Path(tmp);sch=D/'usb-argo.kicad_sch';pcb=D/'usb-argo.kicad_pcb';ver=subprocess.check_output(['kicad-cli','version'],text=True).strip();assert ver.startswith('10.')
 def run(args,rc=0):
  z=subprocess.run(['kicad-cli',*map(str,args)],capture_output=True,text=True);assert z.returncode==rc,(args,z.stdout,z.stderr)
 run(['sch','export','netlist','--format','kicadxml','-o',tmp/'usb.xml',sch]);run(['sch','erc','--format','json','--exit-code-violations','-o',tmp/'erc.json',sch]);run(['pcb','drc','--format','json','--refill-zones','--schematic-parity','--exit-code-violations','-o',tmp/'drc.json',pcb],5)
 for n in ['erc','drc']:
  if ev:(ev/(n+'.json.gz')).write_bytes(gzip.compress((tmp/(n+'.json')).read_bytes(),mtime=0))
 drc=json.loads((tmp/'drc.json').read_text());erc=json.loads((tmp/'erc.json').read_text());x=ET.parse(tmp/'usb.xml');assert not drc['schematic_parity'] and not drc['unconnected_items'] and not any(s['violations'] for s in erc['sheets']);classes=collections.Counter(v['type'] for v in drc['violations']);assert not {'shorting_items','tracks_crossing'}&classes.keys()
 b=k.LoadBoard(str(pcb));a=k.LoadBoard(str(src/'argo-v2.kicad_pcb'));b.BuildConnectivity();conn=b.GetConnectivity();fps={p.GetReference():p for p in b.GetFootprints()};cs={c.get('ref'):c for c in x.findall('.//components/comp')};assert cs.keys()==fps.keys();ss={};schem={(d.get('ref'),d.get('pin')):n.get('name').replace('/','{slash}') for n in x.findall('.//nets/net') for d in n};phys=collections.defaultdict(list)
 for r,f in fps.items():
  for p in f.Pads():
   if not p.GetNumber():continue
   key=r,p.GetNumber();assert schem[key]==p.GetNetname(),key;ss[key]=p.GetNetname();phys[p.GetNetname()].append(p)
 assert ss==schem
 for name,pads in phys.items():
  if len(pads)<2:continue
  # Actual native conductive island, not a comparison of pad net names.
  reached={z.m_Uuid.AsString() for z in conn.GetConnectedItems(pads[0]) if z.GetClass()=='PAD'};assert reached=={p.m_Uuid.AsString() for p in pads},name
 table('pins.tsv',['ref','pad','net','x_mm','y_mm'],[(p.GetParentFootprint().GetReference(),p.GetNumber(),n,f'{p.GetPosition().x/1e6:.6f}',f'{p.GetPosition().y/1e6:.6f}') for n,ps in sorted(phys.items()) for p in sorted(ps,key=lambda q:(q.GetParentFootprint().GetReference(),q.GetNumber(),q.GetPosition().x))]);
 def pin(r,n):return ss[r,str(n)]
 def eq(*keys):return len({pin(r,p) for r,p in keys})==1
 def must(r,net,*pins):assert all(pin(r,p)==net for p in pins),(r,net,pins)
 for net,nums in {'+5V':[2,3,4,5,7],'GND':[8,12,21],'VBUS_EN':[6],'P0_VBUS':[14,15],'P0_CC1':[11],'P0_CC2':[13]}.items():must('U530',net,*nums)
 for r,checks in {'U22':{'+5V':[30],'+3V3':[8],'GND':[12,13,28,31],'SS_MODE':[3],'SS_ATT_N':[27],'SS_CC_HOLD':[29]},'U12':{'+5V':[1],'H1_VBUS':[6],'SS_VBUS_GATE':[3]},'Q601':{'VBUS_EN':[1],'GND':[2],'SS_CC_HOLD':[3]},'Q602':{'SS_ATT_N':[1],'GND':[2],'SS_VBUS_GATE':[3]}}.items():
  for net,nums in checks.items():must(r,net,*nums)
 for r,a1,a2,v in [('R601','+5V','SS_MODE','499k 1%'),('R602','+5V','SS_CC_HOLD','100k'),('R603','+5V','SS_ATT_N','100k'),('R604','VBUS_EN','SS_VBUS_GATE','10k'),('R605','SS_VBUS_GATE','GND','100k'),('R552','VBUS_EN','GND','100k'),('R51','Net-(U12-ILIM)','GND','15k 1%'),('R48','+5V','Net-(U22-PORT)','4.7kΩ'),('R47','H1_VBUS','Net-(U22-VBUS_DET)','910kΩ'),('R6','Net-(J610-CC1)','GND','5.1kΩ'),('R7','Net-(J610-CC2)','GND','5.1kΩ')]:
  assert (pin(r,1),pin(r,2),fps[r].GetValue())==(a1,a2,v),r
 must('U22','Net-(U22-PORT)',4);must('U22','Net-(U22-VBUS_DET)',5);must('U12','Net-(U12-ILIM)',5);assert eq(('R531',1),('U530',10)) and eq(('R531',2),('U530',9));assert fps['R531'].GetValue()=='100k 1%';assert not {'C70','C71','C72','C73','U540','J540'}&fps.keys()
 assert len(phys['SERVICE_VBUS_ISO'])==2;must('J610','SERVICE_VBUS_ISO','A4B9','B4A9');must('J611','H1_VBUS','A4','A9','B4','B9');must('J530','P0_VBUS','A4','A9','B4','B9');assert {'H1_VBUS','P0_VBUS','SERVICE_VBUS_ISO','+5V'}<=phys.keys()
 c2=a.FindFootprintByReference('CN2');
 for p in fps['J699'].Pads():
  old=c2.FindPadByNumber(p.GetNumber());assert old.GetPosition()==p.GetPosition() and old.GetNetname()==p.GetNetname() and old.GetSize()==p.GetSize() and p.GetLayer()==old.GetLayer()
 rows=[]
 # The TI mux is a silicon boundary, never model it as shorted copper. Prove both copper sides independently.
 for orient,cc,pincc,sw in [('CC1','A5',2,((17,'A2'),(16,'A3'),(15,'B10'),(14,'B11'))),('CC2','B5',1,((21,'B3'),(20,'B2'),(19,'A10'),(18,'A11')))]:
  assert eq(('U22',pincc),('J611',cc));
  for idx,((land,rpad),ctrl,cn,mod) in enumerate(zip(sw,[6,7,9,10],[65,66,71,72],[171,169,159,157])):
   assert eq(('U22',ctrl),('J699',cn)) and eq(('U22',land),('J611',rpad));rows.append(('J611',orient,mod,cn,pin('J699',cn),f'U22.{ctrl}↔{land}',pin('J611',rpad),rpad))
 for j,p0,p1,p2,p3,net in [('J611',69,68,163,165,'USB31_D'),('J530',17,18,134,136,'USB30_D'),('J610',98,99,105,103,'USB2')]:
  for orient,side in [('CC1','A'),('CC2','B')]:
   assert eq((j,side+'5'),('U22' if j=='J611' else 'U530' if j=='J530' else ('R6' if side=='A' else 'R7'), (2 if side=='A' else 1) if j=='J611' else (11 if side=='A' else 13) if j=='J530' else 1));
   for pinno,cn,mod,sign in [('6',p0,p2,'P'),('7',p1,p3,'N')]:
    must(j,net+'_'+sign,side+pinno);must('J699',net+'_'+sign,cn);rows.append((j,orient,mod,cn,net+'_'+sign,'direct copper',net+'_'+sign,side+pinno))
 table('orientations.tsv',['connector','active_cc','cm5_module_pin','CN2_footprint_pad','cm5_net','internal_transfer','cable_net','receptacle_pad'],rows)
 wires=[]
 def wiremap(p):
  # Original EDA conversion uses line-oriented top-level wires. Match stroke/UUID too, not text labels.
  return {re.search(r'\(uuid "([^"]+)"\)',v)[1]:re.findall(r'\(xy ([^ ]+) ([^ )]+)\)',v) for v in re.findall(r'(?ms)^\s*\(wire\s+\(pts\s+.*?\(uuid "[^"]+"\)\s*\)',p.read_text())}
 for new,srcglob in [('usb31','2_USB*'),('service','4_Power*')]:
  oldw=wiremap(next(src.glob(srcglob)));nw=wiremap(D/(new+'.kicad_sch'));same=[(new,u,*xy1[0],*xy1[1]) for u,xy1 in nw.items() if oldw.get(u)==xy1 and len(xy1)==2];assert len(same)>=(65 if new=='usb31' else 29);wires+=same
 table('argo-schematic-wires.tsv',['sheet','original_wire_uuid','x1','y1','x2','y2'],sorted(wires));print('Retained source schematic wires:',dict(collections.Counter(row[0] for row in wires)))
 old={t.m_Uuid.AsString():t for t in a.GetTracks()};metrics=collections.defaultdict(lambda:[0.,0,0,0]);preserved=[]
 def geo(t):
  return (t.GetClass(),t.GetLayer(),tuple(t.GetStart()),tuple(t.GetEnd()),tuple(t.GetMid()) if isinstance(t,k.PCB_ARC) else (), (t.GetWidth(k.F_Cu),t.GetDrillValue()) if isinstance(t,k.PCB_VIA) else t.GetWidth())
 for t in b.GetTracks():
  n=t.GetNetname();u=t.m_Uuid.AsString();row=metrics[n];row[1]+=isinstance(t,k.PCB_VIA);row[0]+=0 if isinstance(t,k.PCB_VIA) else t.GetLength()/1e6;row[2]+=1
  if u in old:
   assert geo(old[u])==geo(t),u;row[3]+=1;preserved.append((u,old[u].GetNetname(),n,t.GetClass(),t.GetLayerName()))
 table('argo-copper.tsv',['source_uuid','source_net','result_net','class','layer'],sorted(preserved));table('lengths.tsv',['net','sum_planar_copper_mm','vias','primitives','same_argo_geometry'],[(n,f'{v:.6f}',c,s,a) for n,(v,c,s,a) in sorted(metrics.items())]);
 # Two paths through differential crossbar; same number of vias on the two wires. Excludes package, pads, return reflections and dielectric delay.
 for a1,a2,b1,b2 in [('USB31_TX_P','CTX1_P','USB31_TX_N','CTX1_N'),('USB31_TX_P','CTX2_N','USB31_TX_N','CTX2_P'),('USB31_RX_P','CRX1_N','USB31_RX_N','CRX1_P'),('USB31_RX_P','CRX2_N','USB31_RX_N','CRX2_P')]:
  err=abs(metrics[a1][0]+metrics[a2][0]-metrics[b1][0]-metrics[b2][0]);assert err<.1 and metrics[a2][1]==metrics[b2][1];print(f'{a1}+{a2} vs {b1}+{b2}: planar imbalance {err:.5f} mm')
 print('Verified',len(rows),'orientation-pin paths;',len(preserved),'unchanged Argo copper geometries;',len(ss),'distinct physical ref/pad assignments;',len(phys),'nets.');print('KiCad',ver,'ERC 0; DRC',sum(classes.values()),'rule violations, zero opens, crossings, shorts or parity mismatches.');print('DRC classes:',dict(sorted(classes.items())));print('Groups:',{g.GetName():len(g.GetItems()) for g in b.Groups()})
