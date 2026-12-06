#!/usr/bin/env python3
"""Offline net/copper/ERC/DRC/corner regression, no board/control access."""
import json,subprocess as sp,xml.etree.ElementTree as ET,sys,csv,hashlib
from pathlib import Path
import pcbnew as k
from design import P as expected,IN,OUT,F,V,G
D=Path(__file__).resolve().parent;W=D/'.work';W.mkdir(exist_ok=True);E=D/'evidence';E.mkdir(exist_ok=True)
def cli(*a):sp.run(['kicad-cli',*map(str,a)],check=True,stdout=sp.DEVNULL)
results={}
for folder,name in [('cell','motor'),('star','fanout')]:
 p=D/folder/name;sch=p.with_suffix('.kicad_sch');pcb=p.with_suffix('.kicad_pcb');dr=W/(name+'-drc.json');er=W/(name+'-erc.json');xml=W/(name+'.xml')
 cli('pcb','drc','--schematic-parity','--exit-code-violations','--format','json','-o',dr,pcb);cli('sch','erc','--exit-code-violations','--format','json','-o',er,sch);cli('sch','export','netlist','--format','kicadxml','-o',xml,sch)
 dr=json.loads(dr.read_text());er=json.loads(er.read_text());assert not any(dr[k_]for k_ in ('violations','unconnected_items','schematic_parity'));assert not any(s['violations'] for s in er['sheets']);tree=ET.parse(xml);nets={}
 for net in tree.findall('./nets/net'):
  for nd in net:nets[(nd.get('ref'),nd.get('pin'))]=net.get('name')
 b=k.LoadBoard(str(pcb));fps={f.GetReference():f for f in b.GetFootprints()};pads=0
 for f in fps.values():
  for pad in f.Pads():assert pad.GetNetname()==nets[f.GetReference(),pad.GetNumber()];pads+=1
 if name=='motor':
  assert b.GetCopperLayerCount()==6
  for r,p in expected.items():
   for num,_,n in p.pins:
    if n is not None:assert nets[r,num]==n
  assert IN!=OUT and [nets['R960',str(i)] for i in range(1,5)]==[IN,'MKP','MKN',OUT];assert [nets['U960',str(i)] for i in [2,3]]==['MKP','MKN'];assert [nets['U962',str(i)] for i in [2,9,4,7]]==['MT1','MT2','MT3','MT4'];assert nets['U967','6']==nets['Q960','3']==nets['Q961','3']==F and nets['U968','4']=='TO_R916'; assert nets['U964','1']!=F
  for a in [IN,OUT]:assert any(t.GetNetname()==a and not isinstance(t,k.PCB_VIA) and t.GetWidth()>=k.FromMM(1.55) for t in b.GetTracks())
 else:
  for i in range(971,978):assert nets[f'F{i}','1']=='FEED' and nets[f'F{i}','2']==nets[f'J{i}','2']!='FEED' and nets[f'J{i}','1']=='RETURN' and nets[f'J{i}','3']=='BUS'
  assert len(set(nets[f'J{i}','2'] for i in range(971,978)))==7
 results[name]={'kicad':dr['kicad_version'],'sha256':hashlib.sha256(pcb.read_bytes()).hexdigest(),'components':len(fps),'pads_match_schematic':pads,'copper_layers':b.GetCopperLayerCount(),'tracks_and_vias':len(b.GetTracks()),'drc':0,'erc':0,'unconnected':0,'parity':0}
 # PCB order-independent placement table for local pick and merge, not a nozzle library.
 with (E/(name+'-placement.csv')).open('w') as o:
  w=csv.writer(o);w.writerow(['ref','x_mm','y_mm','angle_deg','side','fp']);w.writerows((r,k.ToMM(f.GetPosition().x),k.ToMM(f.GetPosition().y),f.GetOrientationDegrees(),'B' if f.IsFlipped() else 'F',f.GetFPIDAsString()) for r,f in sorted(fps.items()))
(E/'native.json').write_text(json.dumps(results,indent=2)+'\n');data=sp.check_output([sys.executable,str(D/'corners.py')]);(E/'corners.json').write_bytes(data);print(json.dumps(results,indent=2))
