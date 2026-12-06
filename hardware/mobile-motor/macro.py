#!/usr/bin/env python3
"""KiCad 9/10: capture | place | finish. .work/ is scratch. Freeroute only small signals."""
from design import *
import capture as cap
import subprocess as sp, xml.etree.ElementTree as ET, json, csv
from itertools import product
WR=D/'.work';WR.mkdir(exist_ok=True);DEST=D/'cell';DEST.mkdir(exist_ok=True)
LIB=D/'Motor.pretty';LIB.mkdir(exist_ok=True);name='motor';uid,prop,q,f=cap.uid,cap.prop,cap.q,cap.f
# SiTime datasheet rev 2.1 p9, recommended small-pad SPL, top view. Center lands stagger in X.
(LIB/'SiT1534-J.kicad_mod').write_text('(footprint "SiT1534-J" (version 20240108)(generator pcbnew)(layer "F.Cu")(attr smd) (fp_rect(start -1.1 -.8)(end 1.1 .8)(stroke(width .05)(type default))(fill none)(layer "F.CrtYd")) (fp_rect(start -1 -.6)(end 1 .6)(stroke(width .10)(type default))(fill none)(layer "F.Fab")) '+ ' '.join(f'(pad "{i}" smd rect(at {x} {y})(size {w} {h})(layers "F.Cu" "F.Paste" "F.Mask"))' for i,x,y,w,h in [(1,-.8,0,.4,1.4),(2,-.1,.45,.2,.5),(3,.8,0,.4,1.4),(4,.1,-.45,.2,.5)])+')\n')
def sym(p,name):
 # Reuse primitive graphics only. Electrical types belong to THIS circuit, not the source converter.
 import re
 s,pts,h=cap.symbol(p,name);types=[]
 for pin,n,net in p.pins:
  typ='passive';r=p.ref
  if r.startswith('TP') and net in (G,V):typ='power_out'
  if r=='U963':typ={'GND_F':'power_in','GND_S':'input','IN':'power_in','OUT_F':'power_out','OUT_S':'input','EN':'input'}[n]
  elif r.startswith('U') or r=='Y960':
   if n=='NC':typ='no_connect'
   elif n in ('VCC','GND','VDD','V+','V-','VS'):typ='power_in'
   elif r=='U961' and 'OUT' in n or r=='U966' and pin=='2':typ='open_collector'
   elif r=='U962' and n in ['S1','S2','S3','S4','D']:typ='bidirectional'
   elif (r in ['U965','U968'] and n=='Y') or (r=='Y960' and n=='CLK') or (r=='U967' and n in ['Q','QB']) or (r=='U964' and n in ['RCO','QA','QB','QC','QD']) or (r=='U960' and n=='OUT'):typ='output'
   else:typ='input'
  types.append(typ)
 i=iter(types);s=re.sub(r'\(pin \w+ line',lambda _:'(pin '+next(i)+' line',s);return s,pts,h

def capture():
 embedded=[];external=[];inst=[];links=[];rid=uid('motor-cell');big=[p for p in P.values() if len(p.pins)>2];small=[p for p in P.values() if p not in big]
 for p in P.values():
  r=p.ref; lid='MotorCell:'+r; s,points,h=sym(p,lid);embedded.append(s);external.append(sym(p,r)[0]); a=uid(r)
  if p in big:i=big.index(p);x=58.42+(i%5)*99.06;y=43.18+(i//5)*48.26
  else:i=small.index(p);x=58.42+(i%5)*99.06;y=180.34+(i//5)*15.24
  inst.append(f'(symbol (lib_id {q(lid)})(at {f(x)} {f(y)} 0)(unit 1)(in_bom {"no" if r.startswith("TP") else "yes"})(on_board yes)(uuid {a}) '+prop('Reference',r,x,y-h-4)+prop('Value',p.value,x,y-h-2)+prop('Footprint',p.fp,x,y,True)+prop('MPN',BOM[r],x,y,True)+f'(instances(project "motor"(path "/{rid}"(reference {q(r)})(unit 1)))))')
  for (pn,_,net),(dx,dy,sign) in zip(p.pins,points):
   X=x+dx;Y=y+dy;e=X+sign*2.54;key=r+'_'+pn
   if net is None:links.append(f'(no_connect(at {f(X)} {f(Y)})(uuid {uid(key+"nc")}))');continue
   links.append(f'(wire(pts(xy {f(X)} {f(Y)})(xy {f(e)} {f(Y)}))(stroke(width 0)(type default))(uuid {uid(key+"w")}))');links.append(f'(global_label {q(net)}(shape passive)(at {f(e)} {f(Y)} {180 if sign<0 else 0})(effects(font(size .85 .85))(justify {"right" if sign<0 else "left"}))(uuid {uid(key+"l")}))')
 (DEST/'motor.kicad_sch').write_text(f'(kicad_sch(version 20250114)(generator eeschema)(uuid {rid})(paper "A2")(lib_symbols '+ '\n'.join(embedded)+')\n'+'\n'.join(links+inst)+'\n(sheet_instances(path "/"(page "1"))))\n');(DEST/'MotorCell.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator kicad_symbol_editor)\n'+'\n'.join(external)+')\n')
 (DEST/'sym-lib-table').write_text('(sym_lib_table(version 7)(lib(name "MotorCell")(type "KiCad")(uri "${KIPRJMOD}/MotorCell.kicad_sym")(options "")(descr "")))\n');(DEST/'fp-lib-table').write_text('(fp_lib_table(version 7)(lib(name "Motor")(type "KiCad")(uri "${KIPRJMOD}/../Motor.pretty")(options "")(descr "")))\n')
 (DEST/'motor.kicad_pro').write_text(json.dumps({'meta':{'filename':'motor.kicad_pro','version':1},'board':{'design_settings':{'rules':{'min_clearance':.15,'min_track_width':.18,'min_via_diameter':.6,'min_through_hole_diameter':.30}}},'net_settings':{'meta':{'version':3},'classes':[{'name':'Default','clearance':.15,'track_width':.2,'via_diameter':.6,'via_drill':.3}]}},indent=2)+'\n')
 with (D/'BOM.csv').open('w') as o:
  w=csv.writer(o);w.writerow(['reference','value','footprint','MPN']);w.writerows((p.ref,p.value,p.fp,BOM[p.ref]) for p in P.values())
 sp.run([os.getenv('KICAD_CLI','kicad-cli'),'sch','export','netlist','--format','kicadxml','-o',str(WR/'motor.xml'),str(DEST/'motor.kicad_sch')],check=True)
W,HH=27,25
if __name__=='__main__' and sys.argv[1]=='capture':capture();sys.exit(0)
import pcbnew as k
m=k.FromMM
def pt(x,y):return k.VECTOR2I(m(x),m(y))
def save(b):k.SaveBoard(str(DEST/'motor.kicad_pcb'),b)
def place():
 b=k.BOARD();b.SetFileName(str(DEST/'motor.kicad_pcb'));b.SetCopperLayerCount(6);d=b.GetDesignSettings();d.m_MinClearance=m(.15);d.m_TrackMinWidth=m(.18);d.m_ViasMinSize=m(.6);d.m_MinThroughDrill=m(.30)
 tree=ET.parse(WR/'motor.xml');pmap={};nets={};fps={};boxes={True:[],False:[]}
 for nt in tree.findall('./nets/net'):
  n=nt.get('name');v=k.NETINFO_ITEM(b,n);b.Add(v);nets[n]=v
  for nd in nt:pmap[nd.get('ref'),nd.get('pin')]=(v,nd.get('pinfunction',''),nd.get('pintype',''))
 front={'R960','U960','U961','U962','U963','TP960','TP961','TP967','C964','C965','C966','R961','R962','R963','R964','R965','R966','R967','R968','R969','R970','C973','C974','TP964','TP968'}
 fixed={'R960':(8.3,3),'TP960':(1.95,2.365),'TP961':(14.65,3.635),'U960':(6,9),'U961':(17.5,14),'U962':(18,5),'U963':(6,16),'U964':(7,7),'U967':(18,8),'U966':(18,13),'U968':(18,3),'U965':(6,14)}
 for r in sorted(P,key=lambda r:(r not in fixed,r not in ('R960','TP960','TP961'),-len(P[r].pins),r)):
  p=P[r];lib,mod=p.fp.split(':');fp=k.FootprintLoad(str(LIB if lib=='Motor' else Path(os.getenv('KICAD_FOOTPRINT_DIR','/usr/share/kicad/footprints'))/(lib+'.pretty')),mod);assert fp,p.fp;fp.SetFPID(k.LIB_ID(lib,mod));fp.SetReference(r);fp.SetValue(p.value);fp.SetPath(k.KIID_PATH('/'+uid(r)));fp.SetBoardOnly(False);b.Add(fp);a=r in front;fp.SetOrientationDegrees(p.rot)
  if not a:fp.Flip(pt(0,0),False)
  x,y=fixed.get(r,(min(max(p.xy[0]*.81,2),W-2),min(max((p.xy[1]*.71 if a else (p.xy[1]-11)*.96),2),HH-2)));fp.SetPosition(pt(x,y));fp.Reference().SetVisible(False);fp.Value().SetVisible(False);fps[r]=fp
  box=fp.GetCourtyard(k.F_Cu if a else k.B_Cu).BBox();box=box if box.GetWidth() else fp.GetBoundingBox(False,False);edges=[k.ToMM(v) for v in [box.GetLeft(),box.GetTop(),box.GetRight(),box.GetBottom()]]
  for i,j in sorted(product(range(-88,89),repeat=2),key=lambda v:v[0]**2+v[1]**2):
   dx,dy=i*.25,j*.25;b0,b1,b2,b3=(edges[0]+dx,edges[1]+dy,edges[2]+dx,edges[3]+dy)
   if b0<.3 or b1<.3 or b2>W-.3 or b3>HH-.3 or any(b0<c2+.12 and b2>c0-.12 and b1<c3+.12 and b3>c1-.12 for c0,c1,c2,c3 in boxes[a]):continue
   fp.SetPosition(pt(x+dx,y+dy));boxes[a].append((b0,b1,b2,b3));break
  else:raise RuntimeError(r)
  for pad in fp.Pads():net,func,typ=pmap[r,pad.GetNumber()];pad.SetNet(net);pad.SetPinFunction(func);pad.SetPinType(typ)
 for x1,y1,x2,y2 in [(0,0,W,0),(W,0,W,HH),(W,HH,0,HH),(0,HH,0,0)]:
  e=k.PCB_SHAPE(b);e.SetShape(k.SHAPE_T_SEGMENT);e.SetStart(pt(x1,y1));e.SetEnd(pt(x2,y2));e.SetLayer(k.Edge_Cuts);e.SetWidth(m(.05));b.Add(e)
 for r,pn,n in [('TP960',1,IN),('TP961',4,OUT)]:
  t=k.PCB_TRACK(b);t.SetLayer(k.F_Cu);t.SetNet(nets[n]);t.SetStart(fps[r].FindPadByNumber('1').GetPosition());t.SetEnd(fps['R960'].FindPadByNumber(str(pn)).GetPosition());t.SetWidth(m(1.55));b.Add(t)
 save(b);assert k.ExportSpecctraDSN(b,str(WR/'motor.dsn'))
 # Keep In1 available for return; F, In2-4 and B available for local routing.
 path=WR/'motor.dsn';s=path.read_text();import re
 s=re.sub(r'\n    \(layer In1\.Cu\s*\(type signal\)\s*\(property\s*\(index \d+\)\s*\)\s*\)','',s);s=s.replace('(clearance 200)','(clearance 180)');path.write_text(s)
 # pcbnew may save application defaults into the project when writing a fresh board.
 pp=DEST/'motor.kicad_pro';j=json.loads(pp.read_text());j['net_settings']['classes'][0]['clearance']=.15;pp.write_text(json.dumps(j,indent=2)+'\n')
def finish():
 b=k.LoadBoard(str(DEST/'motor.kicad_pcb'));assert k.ImportSpecctraSES(b,str(WR/'motor.ses'))
 for t in b.GetTracks():
  if isinstance(t,k.PCB_VIA):t.SetViaType(k.VIATYPE_THROUGH);t.SetLayerPair(k.F_Cu,k.B_Cu)
  elif t.GetWidth()<m(.15):t.SetWidth(m(.15))
 # Macro border only, not a carrier milling cut. Add actual copper-to-edge reserve on coupon outline.
 for e in b.GetDrawings():
  if e.GetLayer()==k.Edge_Cuts:
   for get,setp in [(e.GetStart,e.SetStart),(e.GetEnd,e.SetEnd)]:
    v=get();setp(pt(-.4 if v.x==0 else W+.4,-.4 if v.y==0 else HH+.4))
 z=k.ZONE(b);z.SetLayer(k.In1_Cu);z.SetNet(b.FindNet(G));z.SetPadConnection(k.ZONE_CONNECTION_FULL);z.SetLocalClearance(m(.2));z.SetMinThickness(m(.2));o=z.Outline();o.NewOutline()
 for x,y in [(.25,.25),(W-.25,.25),(W-.25,HH-.25),(.25,HH-.25)]:o.Append(m(x),m(y))
 b.Add(z);k.ZONE_FILLER(b).Fill(b.Zones());save(b)
 pp=DEST/'motor.kicad_pro';j=json.loads(pp.read_text());j['board']['design_settings']['rules']['min_track_width']=.15;j['net_settings']['classes'][0]['clearance']=.15;pp.write_text(json.dumps(j,indent=2)+'\n')
if __name__=='__main__':{'place':place,'finish':finish}[sys.argv[1]]()
