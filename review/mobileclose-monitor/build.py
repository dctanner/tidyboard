"""Isolated monitor ECO; exact starting artwork, new project dir in hardware/. No edits to baseline. KiCad 10."""
from pathlib import Path
import sys,re,uuid,shutil,csv,hashlib,math,ctypes,tempfile,subprocess,types,json
import pcbnew as k
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt as edt
P=Path(__file__).resolve().parent;R=P.parents[1];D=P.parent/'mobile7-integration';base=R/'hardware/pragmatic-fit';out=Path(sys.argv[1]).resolve();assert out.parent==base.parent and not out.exists();assert hashlib.sha256((base/'tidyboard.kicad_pcb').read_bytes()).hexdigest()=='59e93e50b4b3f6386228f3f0c76110b3e8f81b6336f648a21251212b366b8c16';shutil.copytree(base,out);bp=out/'tidyboard.kicad_pcb';b=k.LoadBoard(str(bp));L=[k.F_Cu,k.In1_Cu,k.In2_Cu,k.In3_Cu,k.In4_Cu,k.B_Cu];fps={f.GetReference():f for f in b.GetFootprints()};m=k.FromMM;xy=lambda p:(p.x/1e6,p.y/1e6);q=lambda x,y:k.VECTOR2I(round(x*1e6),round(y*1e6));removed=[];original_vias={t.m_Uuid.AsString() for t in b.GetTracks() if isinstance(t,k.PCB_VIA)}
def net(n):
 t=b.FindNet(n)
 if t is None:t=k.NETINFO_ITEM(b,n);b.Add(t)
 return t
def rem(t):removed.append(t);b.Remove(t)
core,host='CORE5_SRC','HOST5_SRC';sda,scl='SAF_SDA','SAF_SCL';rail='G9_AON5';hload='HOST5_REG';rows=[]
# Remove the source spokes up to the load-side capacitor and first bus node; preserve rest of the power bus.
for t in list(b.GetTracks()):
 a,c=xy(t.GetStart()),xy(t.GetEnd())
 if t.GetNetname()=='+5V' and a==c and a==(143.71,143.29):rem(t);continue
 if t.GetLayer()==k.F_Cu and a in [(136.375,140.75),(134.38,142.94)] and t.GetNetname() in ('SERVO_12V_SW','/battery/CHARGE_BAT'):
  rows.append((t.GetNetname(),(*a,0),(*c,0),t.GetWidth()/1e6));rem(t);continue
 if t.GetNetname()=='+5V' and t.GetLayer()==k.B_Cu and (a in [(147.415,134.225),(144.715,134.225),(151.015,134.225)] or c==(147.415,134.225)):rem(t)
 if t.GetNetname()==hload and 150<=a[0]<=157 and 94<=a[1]<=96.7 and (isinstance(t,k.PCB_VIA) or t.GetLayer()==k.F_Cu):t.SetNet(net(host))
fps['U500'].FindPadByNumber('4').SetNet(net(core))
for i in [5,8,9]:fps['U635'].FindPadByNumber(str(i)).SetNet(net(host))
def seg(n,l,a,c,w):
 t=k.PCB_TRACK(b);t.SetStart(q(*a));t.SetEnd(q(*c));t.SetWidth(m(w));t.SetLayer(l);t.SetNet(net(n));b.Add(t)
for x,px in [(150.6,151.5),(151.35,151.5),(155.65,155.5),(156.4,155.5)]:seg(host,k.F_Cu,(px,96.1),(x,96.6),.42)
# 4 existing vias immediately at the VOUT pads now service only the raw host domain.
def zone(n,l,pts,pri):
 z=k.ZONE(b);z.SetNet(net(n));z.SetLayer(l);z.SetPadConnection(k.ZONE_CONNECTION_FULL);z.SetMinThickness(m(.18));z.SetLocalClearance(m(.22));z.SetAssignedPriority(pri);o=z.Outline();o.NewOutline()
 for a in pts:o.Append(q(*a))
 b.Add(z)
def rect(n,l,x,y,u,v,pri):zone(n,l,[(x,y),(u,y),(u,v),(x,v)],pri)
for l in [k.F_Cu,k.B_Cu,k.In3_Cu]:rect(host,l,149.95,95.7,157.02,97.03,850)
for fn,olds,new in [('rail5.kicad_sch',['(global_label "+5V" (shape passive) (at 76.2 58.42'],core),('hostbuck.kicad_sch',[f'(global_label "HOST5_REG" (shape passive) (at 60.96 {y}' for y in [59.69,67.31,69.85]],host)]:
 s=(out/fn).read_text()
 for old in olds:assert s.count(old)==1;s=s.replace(old,re.sub('"[^"]+"','"'+new+'"',old,count=1))
 (out/fn).write_text(s)
uid=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'two-rail/'+s));root='c0ff6298-3bc0-45c7-9f5b-319c9f0b6639';sheet=uid('sheet');parts=[];posmap={};geom=[]
fanout={}
def place(r,fp,mp,pins,bottom,target,rotations,anchor=None):
 nick,nm=fp.split(':');lib=out/'HostBuck.pretty' if nick=='HostBuck' else Path('/usr/share/kicad/footprints')/(nick+'.pretty');f=k.FootprintLoad(str(lib),nm);f.SetFPID(k.LIB_ID(nick,nm));f.SetReference(r);f.SetValue(mp);f.Reference().SetVisible(False);f.Value().SetVisible(False);f.SetBoardOnly(False);f.SetPath(k.KIID_PATH('/'+sheet+'/'+uid(r)));f.SetPosition(q(*target))
 b.Add(f)
 if bottom:f.Flip(f.GetPosition(),k.FLIP_DIRECTION_TOP_BOTTOM)
 layer=f.GetLayer();tc=[(t.GetNetname(),t.GetBoundingBox(),t.GetEffectiveShape(layer)) for t in b.GetTracks() if t.IsOnLayer(layer) and math.dist(target,xy(t.GetPosition()))<30];pc=[(p.GetNetname(),p.GetBoundingBox(),p.GetEffectiveShape(layer)) for ff in fps.values() for p in ff.Pads() if p.IsOnLayer(layer) and math.dist(target,xy(p.GetPosition()))<24];bc=[ff.GetBoundingBox(False,False) for ff in fps.values() if ff.GetLayer()==layer and math.dist(target,xy(ff.GetPosition()))<30];obs=tc+pc
 for i,(name,n,typ) in enumerate(pins,1):
  p=f.FindPadByNumber(str(i));p.SetNet(net(n or f'unconnected-({r}-{name}-Pad{i})'));p.SetPinFunction(name);p.SetPinType(typ if n else 'passive+no_connect')
 alltracks=[t for t in b.GetTracks() if t.GetBoundingBox().Intersects(k.BOX2I(q(target[0]-25,target[1]-25),q(50,50)))];allsh=[(t.GetNetname(),t.GetBoundingBox(),t.GetEffectiveShape(t.GetLayer())) for t in alltracks]+[(p.GetNetname(),p.GetBoundingBox(),p.GetEffectiveShape(p.GetLayer())) for ff in fps.values() if math.dist(target,xy(ff.GetPosition()))<35 for p in ff.Pads()];pad_drills=[(p.GetPosition(),max(p.GetDrillSize())/2e6) for ff in fps.values() if math.dist(target,xy(ff.GetPosition()))<35 for p in ff.Pads() if p.GetDrillSize().x];holes0=[(v.GetPosition(),v.GetDrillValue()/2e6) for v in alltracks if isinstance(v,k.PCB_VIA)]+pad_drills
 counts={};rg=range(-66,67) if r=='U970' else range(-45,46)
 for d,dx,dy in sorted((x*x+y*y,x,y) for x in rg for y in rg):
  found=False
  for ang in rotations:
   f.SetOrientationDegrees(ang);delta=xy(f.FindPadByNumber(anchor).GetPosition()-f.GetPosition()) if anchor else (0,0);f.SetPosition(q(target[0]+dx*.375-delta[0],target[1]+dy*.375-delta[1]));bb=f.GetBoundingBox(False,False);bb.Inflate(m(.22));
   if bb.GetTop()<m(90.9) or any(bb.Intersects(bb0) for bb0 in bc):continue
   near=[(n,sh) for n,bo,sh in obs if bo.Intersects(bb)];
   if any(p.GetNetname()!=n and p.GetEffectiveShape(layer).Collide(sh,m(.27)) for p in f.Pads() for n,sh in near):continue
   if r.startswith('U'):
    bad=False;fans=[]
    for p in f.Pads():
     if p.GetNumber()=='3':continue
     tx,ty=xy(p.GetPosition());fx,fy=xy(f.GetPosition());sx,sy=(math.copysign(1,tx-fx),0) if abs(tx-fx)>abs(ty-fy) else (0,math.copysign(1,ty-fy));t=k.PCB_TRACK(b);t.SetStart(p.GetPosition());t.SetEnd(q(tx+1.1*sx,ty+1.1*sy));t.SetLayer(layer);t.SetWidth(m(.20));shape=t.GetEffectiveShape(layer)
     if p.GetNumber() not in ('4','5','6','8'):
      t.SetNet(p.GetNet());fans.append((p.GetNumber(),None,t));continue
     foundvia=False
     for length in ([1.05,1.55,2.25,3,3.75,4.5] if int(p.GetNumber())%2 else [2.10,2.8,3.5,4.2,1.05]):
      loc=q(tx+length*sx+(tx-fx)*.44*abs(sy),ty+length*sy+(ty-fy)*.44*abs(sx));v=k.PCB_VIA(b);v.SetPosition(loc);v.SetViaType(k.VIATYPE_THROUGH);v.SetLayerPair(k.F_Cu,k.B_Cu);v.SetWidth(m(.55));v.SetDrill(m(.25));v.SetNet(p.GetNet());shv=v.GetEffectiveShape(layer);bv=v.GetBoundingBox();bv.Inflate(m(.30));t.SetEnd(loc);bt=t.GetBoundingBox();bt.Inflate(m(.28));shape=t.GetEffectiveShape(layer)
      if any(p.GetNetname()!=n and shape.Collide(sh,m(.25)) for n,bo,sh in obs if bt.Intersects(bo)):continue
      if any(shv.Collide(sh,m(.28)) for n,bo,sh in allsh if bv.Intersects(bo)) or any((loc-other).EuclideanNorm()/1e6<rad+.44 for other,rad in holes0) or any(pp and (loc-pp.GetPosition()).EuclideanNorm()<m(.86) for _,pp,_ in fans):continue
      if any(shv.Collide(t0.GetEffectiveShape(layer),m(.23)) or (v0 and shape.Collide(v0.GetEffectiveShape(layer),m(.23))) or shape.Collide(t0.GetEffectiveShape(layer),m(.23)) for _,v0,t0 in fans):continue
      if any(z.GetIsRuleArea() and z.GetDoNotAllowVias() and z.Outline().Contains(loc) for z in b.Zones()):continue
      t.SetNet(p.GetNet());fans.append((p.GetNumber(),v,t));foundvia=True;break
     if not foundvia:counts[p.GetNumber()]=counts.get(p.GetNumber(),0)+1;bad=True;break
    if bad:continue
   # Keep unfilled plated vias and insert pins out of new SMT paste areas, including same-net. Metal outside paste may be stitched later.
   if r!='R970' and any(t.IsOnLayer(layer) and isinstance(t,k.PCB_VIA) and bb.Contains(t.GetPosition()) and any(pp.HitTest(t.GetPosition()) for pp in f.Pads()) for t in b.GetTracks()):continue
   found=True;break
  if found:break
 else:raise ValueError(('cannot place '+r,counts))
 if r.startswith('U'):
  for num,v,t in fans:
   if v:
    b.Add(v);tx,ty=xy(t.GetStart());fx,fy=xy(f.GetPosition());sx,sy=(math.copysign(1,tx-fx),0) if abs(tx-fx)>abs(ty-fy) else (0,math.copysign(1,ty-fy));knee=(tx+.85*sx,ty+.85*sy);seg(t.GetNetname(),layer,(tx,ty),knee,.20);t.SetStart(q(*knee))
   b.Add(t);fanout[r+'.'+num]=(*xy(t.GetEnd()),6 if v else L.index(layer))
 fps[r]=f;parts.append((r,mp,fp,pins));posmap[r]=xy(f.GetPosition());geom.append((r,mp,mp,'fit','dual monitor',fp,*posmap[r],f.GetOrientationDegrees(),'B' if bottom else 'F'));print(r,posmap[r],f.GetOrientationDegrees(),flush=True)
shunt='Resistor_SMD:R_Shunt_Vishay_WSK2512_6332Metric_T1.19mm';adc='HostBuck:VSSOP-10_3x3mm_P0.5mm';shutil.copyfile('/usr/share/kicad/footprints/Package_SO.pretty/VSSOP-10_3x3mm_P0.5mm.kicad_mod',out/'HostBuck.pretty/VSSOP-10_3x3mm_P0.5mm.kicad_mod');cap='Capacitor_SMD:C_0402_1005Metric'
for j,raw,load,bottom,srcpos in [(970,core,'+5V',False,(147.415,134.225)),(971,host,hload,True,(153.5,96.6))]:
 r,u,c=[f'{a}{j}' for a in 'RUC'];kp,kn=[n+str(j) for n in ['KPLUS','KMINUS']];place(r,shunt,'WSK25125L000DEA',[(p,n,'power_out' if p=='F-' else 'passive') for p,n in zip(('F+','S+','S-','F-'),(raw,kp,kn,load))],bottom,srcpos,[0,90,180,270],'1');
 nms='A1 A0 ALERT SDA SCL VS GND VBUS IN- IN+'.split();nets=['GND','GND' if j==970 else rail,None,sda,scl,rail,'GND',load,kn,kp];place(u,adc,'INA228AIDGSR',[(p,n,'passive') for p,n in zip(nms,nets)],bottom,posmap[r],[0,90,180,270]);place(c,cap,'GRM155R71C104KA88D',[('1',rail,'passive'),('2','GND','passive')],bottom,xy(fps[u].FindPadByNumber('6').GetPosition()),[0,180,90,270]);
 for n,a,d in [(kp,r+'.2',u+'.10'),(kn,r+'.3',u+'.9'),(load,r+'.4',u+'.8'),(rail,u+'.6',c+'.1'),('GND',u+'.7',c+'.2'),('GND',u+'.1',u+'.7'),(nets[1],u+'.2',u+('.1' if j==970 else '.6'))]:rows.append((n,a,d,.20))
# Direct source copper, broad local force pair to the physical land. Leave core return/ref and host FB where they are.
for raw,load,r,x,y,layer in [(core,'+5V','R970',147.415,134.225,k.F_Cu),(host,hload,'R971',153.5,96.6,k.B_Cu)]:
 px,py=xy(fps[r].FindPadByNumber('1').GetPosition());qx,qy=xy(fps[r].FindPadByNumber('4').GetPosition());layers=[layer,k.In2_Cu,k.In3_Cu] if raw==core else [layer,k.In3_Cu];
 for ll in layers:rect(raw,ll,min(x,px)-.9,min(y,py)-.77,max(x,px)+.9,max(y,py)+.77,853)
 for ll in [layer,k.In3_Cu]:rect(load,ll,qx-1.35,qy-1.24,qx+1.35,qy+1.24,855)
 # Dense off-pad stitching on dedicated lands: through barrels to available force planes; never short the sense pads.
 for pin,n,xx,yy in [('1',raw,px,py),('4',load,qx,qy)]:
  pd=fps[r].FindPadByNumber(pin);bank=[]
  for nx,ny in sorted([(xx+dx*.375,yy+dy*.375) for dx in range(-6,7) for dy in range(-6,7)],key=lambda pp:math.dist(pp,(xx,yy))):
   pos=q(nx,ny);v=k.PCB_VIA(b);v.SetViaType(k.VIATYPE_THROUGH);v.SetLayerPair(k.F_Cu,k.B_Cu);v.SetWidth(m(.60));v.SetDrill(m(.28));v.SetPosition(pos);v.SetNet(net(n));sh=v.GetEffectiveShape(k.F_Cu)
   if abs(nx-xx)>1.30 or abs(ny-yy)>1.19:continue
   if any((isinstance(t,k.PCB_VIA) and (t.GetPosition()-pos).EuclideanNorm()<m(.81)) or (t.GetNetname()!=n and t.GetBoundingBox().Centre().x and sh.Collide(t.GetEffectiveShape(t.GetLayer()),m(.27))) for t in b.GetTracks() if math.dist((nx,ny),xy(t.GetPosition()))<25):continue
   if any(pp.GetNetname()!=n and sh.Collide(pp.GetEffectiveShape(ll),m(.27)) for ff in fps.values() if math.dist((nx,ny),xy(ff.GetPosition()))<30 for pp in ff.Pads() for ll in (k.F_Cu,k.B_Cu) if pp.IsOnLayer(ll)):continue
   if any(z.GetIsRuleArea() and z.GetDoNotAllowVias() and z.Outline().Contains(pos) for z in b.Zones()):continue
   b.Add(v);bank.append((nx,ny))
   if len(bank)>=4:break
  print('force bank',n,bank,flush=True)
# Write an independent native schematic sheet, all pin names explicit, force and potential terminals deliberately distinct.
sys.path.insert(0,str(R/'hardware/guard/tools'));import capture as dr
emb=[];sl=[];syms=[];links=[]
for j,(r,mp,fp,pins) in enumerate(parts):
 pp=types.SimpleNamespace(ref=r,value=mp,mpn=mp,fp=fp,pins=[(str(i),name,n,typ) for i,(name,n,typ) in enumerate(pins,1)]);lid='DualMonitor:'+r;s,pos,h=dr.sym(pp,lid);emb.append(s);sl.append(dr.sym(pp,r)[0]);x,y=round((65+(j%3)*80)/1.27)*1.27,round((58+j//3*54)/1.27)*1.27;syms.append(f'(symbol(lib_id "{lid}") {dr.at(x,y)}(unit 1)(in_bom yes)(on_board yes)(uuid {uid(r)})'+dr.prop('Reference',r,x,y-h-4.6)+dr.prop('Value',mp,x,y-h-2.4)+dr.prop('Footprint',fp,x,y,True)+f'(instances(project "tidyboard"(path "/{root}/{sheet}"(reference "{r}")(unit 1)))))');
 for (num,nm,n,_),(dx,dy,sgn) in zip(pp.pins,pos):
  a,b0=x+dx,y+dy;edge=a+sgn*2.54;tag=r+'.'+num
  if not n:links.append(f'(no_connect (at {dr.fmt(a)} {dr.fmt(b0)})(uuid {uid(tag+"nc")}))');continue
  links.append(f'(wire(pts(xy {dr.fmt(a)} {dr.fmt(b0)})(xy {dr.fmt(edge)} {dr.fmt(b0)}))(stroke(width 0)(type default))(uuid {uid(tag+"w")}))(global_label "{n}" (shape passive) {dr.at(edge,b0,180 if sgn<0 else 0)}(effects(font(size .85 .85))(justify {"right" if sgn<0 else "left"}))(uuid {uid(tag+"l")}))')
(out/'dual-monitor.kicad_sch').write_text(f'(kicad_sch(version 20250114)(generator eeschema)(uuid {uid("capture")})(paper "A3")(lib_symbols '+'\n'.join(emb)+')\n'+'\n'.join(links+syms)+')\n');(out/'DualMonitor.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator kicad_symbol_editor)\n'+'\n'.join(sl)+')\n');f='tidyboard.kicad_sch';(out/f).write_text((base/f).read_text().rstrip()[:-1]+f'(sheet(at 195 165)(size 61 18)(stroke(width 0)(type default))(fill(color 0 0 0 0))(uuid {sheet})(property "Sheetname" "Signed output currents"(at 195 164 0)(effects(font(size 1.6 1.6))(justify left bottom)))(property "Sheetfile" "dual-monitor.kicad_sch"(at 195 184 0)(effects(font(size 1.2 1.2))(justify left top)))(instances(project "tidyboard"(path "/{root}"(page "13"))))))\n');f='sym-lib-table';(out/f).write_text((base/f).read_text().rstrip()[:-1]+'\n(lib (name "DualMonitor") (type "KiCad") (uri "${KIPRJMOD}/DualMonitor.kicad_sym") (options "") (descr ""))\n)\n');
with (out/'population.csv').open('a') as f:csv.writer(f).writerows(geom)
# nearest existing AON pad, native GND planes on both outer layers. Use private bus between ADCs only; supervisor attaches on integrated board.
def nearpin(n,origin):
 return min([(math.dist(origin,xy(t.GetPosition())),(*xy(t.GetPosition()),6)) for t in b.GetTracks() if isinstance(t,k.PCB_VIA) and t.GetNetname()==n and t.m_Uuid.AsString() in original_vias and 106.5<xy(t.GetPosition())[0]<185.8 and math.dist(xy(t.GetPosition()),origin)>4])[1]
for u in ['U970','U971']:
 rows.append((rail,u+'.6','U970.6' if u=='U971' else nearpin(rail,posmap[u]),.20));rows.append(('GND',u+'.7',nearpin('GND',posmap[u]),.20))
rows+= [(sda,'U970.4','U971.4',.2),(scl,'U970.5','U971.5',.2)]
rows += [('+5V','C501.1','R970.4',.70)]
# Give each fine-pitch terminal its own explicit fan-out; both absolute ends and direction are derived from the placed pad bank. Keep nonparticipating ALERT NC.
ends={}
ends.update(fanout)
rows=[(n,ends.get(a,a),ends.get(c,c),w) for n,a,c,w in rows];rows.sort(key=lambda row:-int(row[0] in (scl,sda) or (row[0]=='+5V' and row[3]<.3)))
# Existing routing search sized to real peninsula; operate on density-limited subregion, not a donor board.
text=(D/'routes.py').read_text();common=text[text.index('step=.125'):text.index('# Padless remnant')].replace('xmin,ymin=96,99; W,H=998,805','xmin,ymin=106,90; W,H=737,801');exec(common);[trackobs(t) for t in b.GetTracks()];# The router must exclude insulated drill walls on ALL foils, including nonplated sockets, not only pads rendered on each layer.
for ff in fps.values():
 for p in ff.Pads():
  if p.GetAttribute()!=k.PAD_ATTRIB_NPTH:continue
  x0,y0=idx(xy(p.GetPosition()));r0=math.ceil((max(p.GetDrillSize())/2e6+.2)/step)
  for ln in range(6):obs.append(('',ln,'ellipse',((x0-r0,y0-r0,x0+r0,y0+r0),)))
engine=text[text.index('work=Path(tempfile.mkdtemp())'):text.index('b.BuildConnectivity();k.ZONE_FILLER')];engine=re.sub('maskpoly=\\[.*?\\];area=',"maskpoly=[(135.9,91.95),(137.2,90.8),(169.8,90.8),(171,92),(171,100.5),(186,100.5),(186,188),(106.3,188),(106.3,100.5),(135.9,100.5)];area=",engine);engine=engine.replace('return s[:2],[s[2]]','return s[:2],list(range(6)) if s[2]==6 else [s[2]]').replace('width/2+.2+.25','width/2+guard').replace('diam/2+.35','diam/2+vguard').replace('else .65','else .52').replace('else .30','else .25').replace('result=route(width);','guard=.30;vguard=.42;result=route(width)\n if result is None:guard=.24;vguard=.38;result=route(width)\n if result is None:guard=.205;vguard=.35;result=route(width)\n ');output=out;exec(engine);b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(bp),b);(output/'monitor-routes.json').write_text(json.dumps(status,indent=1)+'\n');print('saved',bp)
