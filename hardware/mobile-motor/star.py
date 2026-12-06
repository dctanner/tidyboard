#!/usr/bin/env python3
"""Passive fused fanout only; optional loom PCB, not an active daughter. Native, no autorouter."""
from pathlib import Path
import os,sys,json,xml.etree.ElementTree as ET,subprocess as sp
from design import D,Part
import capture as c,pcbnew as k
O=D/'star';O.mkdir(exist_ok=True);W=D/'.work';W.mkdir(exist_ok=True)
G='RETURN';P='FEED';T='BUS';ps={};B={}
def add(r,v,fp,nn,nets,xy,mpn,rot=0):ps[r]=Part(r,v,fp,list(zip(map(str,range(1,len(nn)+1)),nn,nets)),xy,rot);B[r]=mpn
add('J970','TRUNK - keyed 4p','Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical',['GND','PWR','DAT','KEY'],[G,P,T,None],(7,10),'B4B-XH-A(LF)(SN)')
for i,role in enumerate(['YAW','SHOULDER','ELBOW','WRIST','GRIP','LEFT_W','RIGHT_W']):
 x=7+i*11;y=36.5
 add('J'+str(971+i),role,'Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical',['GND','PWR','DAT'],[G,'F_'+role,T],(x,y),'B3B-XH-A(LF)(SN)');add('F'+str(971+i),'2A MINI 0297002.WXNV','Fuse:Fuseholder_Blade_Mini_Keystone_3568',['SRC','LOAD'],[P,'F_'+role],(x+2.5,19),'Keystone 3568 + Littelfuse 0297002.WXNV',-90)
sy=[];syext=[];ins=[];links=[];rid=c.uid('passive-star');q,f,prop=c.q,c.f,c.prop
for i,p in enumerate(ps.values()):
 lid='Fanout:'+p.ref;s,pts,h=c.symbol(p,lid);sy.append(s.replace('pin power_out line','pin passive line'));syext.append(c.symbol(p,p.ref)[0].replace('pin power_out line','pin passive line'));x=48.26+83.82*(i%4);y=30.48+(i//4)*40.64
 ins.append(f'(symbol(lib_id {q(lid)})(at {f(x)} {f(y)} 0)(unit 1)(in_bom yes)(on_board yes)(uuid {c.uid("star"+p.ref)}) '+prop('Reference',p.ref,x,y-h-4)+prop('Value',p.value,x,y-h-2)+prop('Footprint',p.fp,x,y,True)+prop('MPN',B[p.ref],x,y,True)+f'(instances(project "fanout"(path "/{rid}"(reference {q(p.ref)})(unit 1)))))')
 for (pn,_,n),(a,b,d) in zip(p.pins,pts):
  X=x+a;Y=y+b;e=X+d*2.54;u=p.ref+pn
  if not n:links.append(f'(no_connect(at {f(X)} {f(Y)})(uuid {c.uid(u+"SNC")}))');continue
  links.append(f'(wire(pts(xy {f(X)} {f(Y)})(xy {f(e)} {f(Y)}))(stroke(width 0)(type default))(uuid {c.uid(u+"Sw")}))');links.append(f'(global_label {q(n)}(shape passive)(at {f(e)} {f(Y)} {180 if d<0 else 0})(effects(font(size 1 1))(justify {"right" if d<0 else "left"}))(uuid {c.uid(u+"Sl")}))')
(O/'fanout.kicad_sch').write_text(f'(kicad_sch(version 20250114)(generator eeschema)(uuid {rid})(paper "A3")(lib_symbols '+'\n'.join(sy)+')\n'+'\n'.join(ins+links)+'(sheet_instances(path "/"(page "1"))))\n');(O/'Fanout.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator kicad_symbol_editor)\n'+'\n'.join(syext)+')\n');(O/'sym-lib-table').write_text('(sym_lib_table(version 7)(lib(name "Fanout")(type "KiCad")(uri "${KIPRJMOD}/Fanout.kicad_sym")(options "")(descr "")))\n')
sp.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(W/'star.xml'),str(O/'fanout.kicad_sch')],check=True)
M=k.FromMM
def pt(x,y):return k.VECTOR2I(M(x),M(y))
b=k.BOARD();b.SetFileName(str(O/'fanout.kicad_pcb'));b.SetCopperLayerCount(2);nets={};pmap={};fps={}
for n in ET.parse(W/'star.xml').findall('./nets/net'):
 key=n.get('name');v=k.NETINFO_ITEM(b,key);b.Add(v);nets[key]=v
 for d in n:pmap[d.get('ref'),d.get('pin')]=(v,d.get('pinfunction',''),d.get('pintype',''))
for p in ps.values():
 lib,n=p.fp.split(':');fp=k.FootprintLoad('/usr/share/kicad/footprints/'+lib+'.pretty',n);fp.SetReference(p.ref);fp.SetValue(p.value);fp.SetFPID(k.LIB_ID(lib,n));fp.SetPath(k.KIID_PATH('/'+c.uid('star'+p.ref)));fp.SetBoardOnly(False);fp.SetPosition(pt(*p.xy));fp.SetOrientationDegrees(p.rot);fp.Reference().SetVisible(False);fp.Value().SetVisible(False);b.Add(fp);fps[p.ref]=fp
 for pad in fp.Pads():v,func,typ=pmap[p.ref,pad.GetNumber()];pad.SetNet(v);pad.SetPinFunction(func);pad.SetPinType(typ)
def wire(n,l,w,*vec):
 for a,z in zip(vec,vec[1:]):
  if a==z:continue
  tr=k.PCB_TRACK(b);tr.SetLayer(l);tr.SetWidth(M(w));tr.SetNet(nets[n]);tr.SetStart(pt(*a));tr.SetEnd(pt(*z));b.Add(tr)
def xy(r,p):v=fps[r].FindPadByNumber(str(p)).GetPosition();return (k.ToMM(v.x),k.ToMM(v.y))
F=k.F_Cu;BB=k.B_Cu;feed=[];ret=[];data=[]
for i in range(7):
 j='J'+str(971+i);fu='F'+str(971+i);ai=xy(fu,1);ao=xy(fu,2);nj=ps[j].pins[1][2];feed.append(ai);ret.append(xy(j,1));data.append(xy(j,3));wire(nj,F,1,ao,xy(j,2));wire(G,BB,1.35,ret[-1],(ret[-1][0],40.7));wire(T,BB,.32,data[-1],(data[-1][0],34.6))
for i in range(7):
 fu='F'+str(971+i);fp=fps[fu]
 for num in ['1','2']:
  pads=[p for p in fp.Pads() if p.GetNumber()==num];wire(ps[fu].pins[int(num)-1][2],F,1.45,*[(k.ToMM(p.GetPosition().x),k.ToMM(p.GetPosition().y))for p in pads])
wire(P,F,1.65,xy('J970',2),feed[0],*feed[1:]);wire(G,BB,1.65,xy('J970',1),(3.3,13.7),(3.3,39.5),(4.5,40.7),*((x,40.7)for x,y in ret));wire(T,BB,.32,xy('J970',3),(12,34.6),*((x,34.6)for x,y in data))
for x1,y1,x2,y2 in [(1,4,83,4),(83,4,83,44),(83,44,1,44),(1,44,1,4)]:e=k.PCB_SHAPE(b);e.SetShape(k.SHAPE_T_SEGMENT);e.SetStart(pt(x1,y1));e.SetEnd(pt(x2,y2));e.SetLayer(k.Edge_Cuts);e.SetWidth(M(.05));b.Add(e)
for j in [r for r in ps if r.startswith('J')]:p=ps[j];e=k.PCB_TEXT(b);e.SetText(p.value.split()[0]);e.SetLayer(k.F_SilkS);e.SetTextSize(pt(.85,.85));e.SetTextThickness(M(.15));e.SetPosition(pt(22,10) if j=='J970' else pt(p.xy[0]+2.5,p.xy[1]+5.5));b.Add(e)
k.SaveBoard(str(O/'fanout.kicad_pcb'),b)
import csv
with (O/'BOM.csv').open('w')as o:w=csv.writer(o);w.writerow(['ref','role','MPN','footprint']);w.writerows((r,p.value,B[r],p.fp)for r,p in ps.items())
