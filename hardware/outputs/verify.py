#!/usr/bin/env python3
"""Check the *saved files*. Does not rerun placement or autorouting. KiCad 10 required."""
import collections,csv,os,subprocess,xml.etree.ElementTree as ET
from pathlib import Path
import pcbnew as k
D=Path(__file__).resolve().parent;os.chdir(D);reports=D/'checks';reports.mkdir(exist_ok=True);work=D/'.work';work.mkdir(exist_ok=True)
G='GND'; pack='+PACK_PROTECTED'; rail='+5V_CM5'; servo='+12V_SERVO'; maps=[];bom=[];metrics=[]
def run(*a):subprocess.run(a,check=True)
for name in ['rail5','servo12','usbhosts']:
 p=D/name/name;sch=str(p)+'.kicad_sch';pcb=str(p)+'.kicad_pcb';xml=work/(name+'.xml')
 run('kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(xml),sch)
 run('kicad-cli','sch','erc','--exit-code-violations','-o',str(reports/(name+'-erc.rpt')),sch)
 run('kicad-cli','pcb','drc','--schematic-parity','--exit-code-violations','-o',str(reports/(name+'-drc.rpt')),pcb)
 tree=ET.parse(xml);source={};actual={};b=k.LoadBoard(pcb); assert b.GetCopperLayerCount()==4
 for net in tree.findall('./nets/net'):
  for nd in net.findall('node'):source[(nd.get('ref'),nd.get('pin'))]=net.get('name')
 for f in b.GetFootprints():
  for pad in f.Pads():
   if pad.GetNumber():
    pair=f.GetReference(),pad.GetNumber();v=pad.GetNetname();assert pair not in actual or actual[pair]==v;actual[pair]=v
  if not f.GetReference().startswith('TP'):bom.append((name,f.GetReference(),f.GetValue(),f.GetFPIDAsString()))
 assert source==actual,(name,source.items()^actual.items())
 def pins(ref,expected):
  for num,n in expected.items():assert actual[ref,str(num)]==n,(name,ref,num,n)
 if name=='rail5':
  pins('F500',{1:pack,2:'BUCK_VIN'});pins('U500',{2:'BUCK_VIN',3:G,4:rail,5:'TRIM5'});pins('R500',{1:'TRIM5',2:G});pins('TP502',{1:rail});assert '264R' in b.FindFootprintByReference('R500').GetValue()
 if name=='servo12':
  pins('U510',{1:'S_EN',2:'S_VCC',5:G,6:'S_FSW',7:pack,8:'S_SW1',9:G,10:'S_SW2',11:'S_PRE',12:'S_ISP',13:'S_ISN',14:'S_FB',15:'S_COMP',17:G,18:'S_VCC',19:'S_BOOT2',20:'S_BOOT1'});pins('L510',{1:'S_SW1',2:'S_SW2'});pins('R510',{1:'S_PRE',2:servo});pins('R511',{1:'S_PRE',2:'S_ISP'});pins('R512',{1:servo,2:'S_ISN'});pins('R513',{1:'S_FEED',2:'S_FB'});pins('R514',{1:'S_FB',2:G});pins('R515',{1:servo,2:'S_FEED'});pins('TP512',{1:servo});assert servo!=pack
 if name=='usbhosts':
  for i,s in enumerate(['530','540']):
   u='U'+s;j='J'+s;vb=f'P{i}_VBUS';cc1=f'P{i}_CC1';cc2=f'P{i}_CC2';dp=f'USB3{i}_D_P';dm=f'USB3{i}_D_N';ret=f'P{i}_RTN';ref=f'P{i}_REF'
   pins(u,{2:rail,3:rail,4:rail,5:rail,6:'CM5_VBUS_EN',7:rail,8:G,9:ret,10:ref,11:cc1,12:G,13:cc2,14:vb,15:vb,21:G});pins(j,dict(A1=G,A12=G,B1=G,B12=G,SH=G,A4=vb,A9=vb,B4=vb,B9=vb,A5=cc1,B5=cc2,A6=dp,B6=dp,A7=dm,B7=dm));pins('D'+s,{1:dp,6:dp,3:dm,4:dm,2:G,5:vb});pins('TP'+s,{1:dp});pins('TP'+str(int(s)+1),{1:dm});pins('R'+str(int(s)+1),{1:ref,2:ret})
   owners={r for (r,p),n in actual.items() if n==vb};assert owners=={u,j,'D'+s,'C'+str(int(s)+3)},owners
 for (r,p),v in sorted(actual.items()):maps.append((name,r,p,v))
 tracks=[t for t in b.GetTracks() if not isinstance(t,k.PCB_VIA)];vias=[v for v in b.GetTracks() if isinstance(v,k.PCB_VIA)];layers=collections.Counter(b.GetLayerName(t.GetLayer()) for t in tracks);board_dims=b.GetBoardEdgesBoundingBox();
 assert all(t.GetNetname()==G for t in tracks if t.GetLayer()==k.In1_Cu),'non-ground routes split reference layer'
 metrics.append((name,len(list(b.GetFootprints())),len(actual),len(tracks),len(vias),len(list(b.Zones())),','.join(f'{s}:{n}' for s,n in sorted(layers.items())),round(k.ToMM(board_dims.GetWidth()),2),round(k.ToMM(board_dims.GetHeight()),2)))
for path,head,rows in [('net-map.csv',('block','ref','pad','net'),maps),('bom.csv',('block','ref','value or manufacturer part','footprint'),sorted(bom)),('checks/layout.csv',('block','footprints','mapped pins','track segments','vias','zones','segments by layer','width mm','height mm'),metrics)]:
 with open(path,'w',newline='') as f: w=csv.writer(f,lineterminator='\n'); w.writerow(head);w.writerows(rows)
print(f'PASS: all {len(maps)} mapped pins match between exported schematics and saved PCBs; 2 independent switched VBUS nets, 4 data nets, 2 regulator pinouts checked.')
