"""Compose a separate single-carrier inspection article from pinned native cells; KiCad 10 only.
Run from any cwd. Refill after the physical seams are routed. Never modify the selected carrier.
"""
from pathlib import Path
import re, shutil, subprocess, uuid, json, math, csv
import pcbnew as k
import park_port
D=Path(__file__).resolve().parent; H=D.parents[1]/'hardware'; base=H/'size25-six'; dst=H/'mobile7-candidate'; cut=H/'mobile7-maincut'; mot=H/'mobile-motor'; dst.mkdir(exist_ok=True)
for p in base.iterdir():
 if p.suffix in ('.kicad_pro','.kicad_pcb','.kicad_sch','.kicad_dru','.kicad_sym') or p.name.endswith('lib-table'):shutil.copy2(p,dst/p.name)
 if p.suffix=='.pretty' or p.name=='mechanical':shutil.copytree(p,dst/p.name,dirs_exist_ok=True)
subprocess.run(['python3',str(mot/'apply.py'),str(dst)],check=True)
# Copy symbol/footprint libraries; project-local URIs remain portable.
for p in [mot/'cell/MotorCell.kicad_sym',cut/'CutParts.kicad_sym']:shutil.copy2(p,dst/p.name)
shutil.copytree(mot/'Motor.pretty',dst/'Motor.pretty',dirs_exist_ok=True)
mod='MSOP-10_3x3mm_P0.5mm';shutil.copy2(Path('/usr/share/kicad/footprints/Package_SO.pretty')/(mod+'.kicad_mod'),dst/'Motor.pretty');p=dst/'MotorCell.kicad_sym';p.write_text(p.read_text().replace('Package_SO:'+mod,'Motor:'+mod))
for lib,entries in [('sym',[('MotorCell','MotorCell.kicad_sym'),('CutParts','CutParts.kicad_sym'),('ParkProof','ParkProof.kicad_sym')]),('fp',[('Motor','Motor.pretty'),('Crystal','${KICAD10_FOOTPRINT_DIR}/Crystal.pretty')])]:
 p=dst/(lib+'-lib-table');p.write_text(p.read_text().rstrip()[:-1]+''.join('\n(lib (name "'+n+'") (type "KiCad") (uri "'+('' if v.startswith('$') else '${KIPRJMOD}/')+v+'") (options "") (descr ""))' for n,v in entries)+'\n)\n')
def port_types(s):
 # Electrical power flows through the series shunts, not from test pads. Annotate one force terminal per downstream rail as delivered power.
 for r in ('U940','U941'):s=s.replace(f'(symbol "{r}_1_1" (pin passive line',f'(symbol "{r}_1_1" (pin power_out line')
 for r in ('TP965','TP966'):s=s.replace(f'(symbol "{r}_1_1" (pin power_out line',f'(symbol "{r}_1_1" (pin passive line')
 return s
for fn in ['CutParts.kicad_sym','MotorCell.kicad_sym']:
 p=dst/fn;p.write_text(port_types(p.read_text()))
def sub(file,pairs):
 p=dst/(file+'.kicad_sch');s=p.read_text()
 for pattern,text in pairs:
  s,count=re.subn(pattern,text,s);assert count==1,(file,pattern,count)
 p.write_text(s)
# Exact physical branch sides, not aliases across a sensor.
for file,net,new,positions in [('rail5','+5V','FIVE_IN',['76.2 58.42','231.14 114.3']),('battery','+PACK_PROTECTED','RUN_IN',['123.1900 420.3700','238.7600 415.2900','45.7200 447.0400']),('guard','GPIO22','TO_R916',['511.81 259.08']),('servo','SERVO_12V_SW','MOTOR_CABLE',['304.8 199.39'])]:
 sub(file,[(r'global_label "'+re.escape(net)+r'"(?= \(shape \w+\) \(at '+re.escape(pos)+' )','global_label "'+new+'"') for pos in positions])
root='c0ff6298-3bc0-45c7-9f5b-319c9f0b6639'; pro=dst/'tidyboard.kicad_pro';bp=pro.with_suffix('.kicad_pcb');b=k.LoadBoard(str(bp)); mm=k.FromMM
def pt(x,y):return k.VECTOR2I(round(x*1e6),round(y*1e6))
def net(n):
 a=b.FindNet(n)
 if a is None:a=k.NETINFO_ITEM(b,n);b.Add(a)
 return a
rename={'MOTOR_MON':'PARK_PROOF','HOST_3V3':'+3V3','GPIO22_ARM':'GPIO22','RUN_OUT':'+PACK_PROTECTED','FIVE_OUT':'+5V','SERVO12_C911':'SERVO_12V_SW'}
fps={f.GetReference():f for f in b.GetFootprints()}
def pad(r,p):return fps[r].FindPadByNumber(str(p))
splits={'RUN_IN':['Q301.2','U301.4','C303.1'],'FIVE_IN':['U500.4','C501.1'],'MOTOR_CABLE':['J800.2'],'TO_R916':['R916.1']}
removed=[] # Keep detached pcbnew SWIG proxy objects alive until save.
for n,ports in splits.items():
 pads=[pad(*s.split('.')) for s in ports];old=pads[0].GetNetname();poss=[p.GetPosition() for p in pads];adj=lambda a,rad:any((a-pos).EuclideanNorm()<rad*1e6 for pos in poss)
 for t in list(b.GetTracks()):
  if t.GetNetname()!=old:continue
  a,c=t.GetStart(),t.GetEnd()
  keep=(n=='FIVE_IN' and t.GetLayer()==k.B_Cu and (a.x+c.x)/2>mm(148) and adj(a,4) and adj(c,4)) or (n=='RUN_IN' and t.GetLayer()==k.F_Cu and not isinstance(t,k.PCB_VIA) and t.GetWidth()==mm(.2) and adj(a,2) and adj(c,2))
  if keep:t.SetNet(net(n))
  elif (n=='RUN_IN' and adj(a,3.5) and t.GetLayer()==k.B_Cu) or adj(a,2.6 if n=='RUN_IN' else (1.2 if n=='FIVE_IN' else .15)) or adj(c,2.6 if n=='RUN_IN' else (1.2 if n=='FIVE_IN' else .15)):removed.append(t);b.Remove(t)
 for p in pads:p.SetNet(net(n))
# Preserve J530 lateral mating access; replace only straight east perimeter with one extension.
for e in list(b.GetDrawings()):
 if e.GetLayer()==k.Edge_Cuts and e.GetStart()==pt(188.6,102.5) and e.GetEnd()==pt(188.6,196.2):b.Remove(e);break
else:raise Exception('input edge changed')
outline=[(188.6,102.5),(188.6,124.5),(217,124.5),(220,127.5),(220,191),(217,194),(188.6,194),(188.6,196.2)]
for a,c in zip(outline,outline[1:]):
 e=k.PCB_SHAPE(b);e.SetShape(k.SHAPE_T_SEGMENT);e.SetLayer(k.Edge_Cuts);e.SetWidth(mm(.05));e.SetStart(pt(*a));e.SetEnd(pt(*c));b.Add(e)
rootp=dst/'tidyboard.kicad_sch';rt=rootp.read_text().rstrip()[:-1]
grp=k.PCB_GROUP(b);grp.SetName('Mobile motor local routing');b.Add(grp)
# No blanket clearance relaxation. Only the already validated motor cell uses its 0.15-mm local process (vs original min 0.10). No seam is a member.
dru=bp.with_suffix('.kicad_dru');dru.write_text(dru.read_text()+'''\n(rule "Mobile governor local signal" (condition "A.memberOfGroup('Mobile motor local routing')") (constraint track_width (min 0.15mm)))
(rule "Mobile governor within cell" (condition "A.memberOfGroup('Mobile motor local routing') && B.memberOfGroup('Mobile motor local routing')") (constraint clearance (min 0.15mm)))\n''')
for i,(name,folder,xy,rot) in enumerate([('maincut',cut,(190,193),90),('motor',mot/'cell',(191,126),0)]):
 sheet=str(uuid.uuid5(uuid.NAMESPACE_URL,'mobile7/'+name));s=port_types((folder/(name+'.kicad_sch')).read_text());sr=re.search(r'\(uuid "?([0-9a-f-]+)',s)[1];s=s.replace('(project "'+name+'"','(project "tidyboard"').replace('"/'+sr+'"','"/'+root+'/'+sheet+'"');s=re.sub(r'\(sheet_instances\s*\(path "/"\s*\(page "1"\)\)\)','',s)
 for old,new in rename.items():s=s.replace('global_label "'+old+'"','global_label "'+new+'"')
 if name=='motor':s=s.replace('Package_SO:'+mod,'Motor:'+mod)
 if name=='maincut':
  s=s.replace('"Value" "MOTOR_MON"','"Value" "PARK_PROOF"');p=dst/'CutParts.kicad_sym';p.write_text(p.read_text().replace('"Value" "MOTOR_MON"','"Value" "PARK_PROOF"'))
  # Same physical veto clears U967 as well as sinking U905. This requires a NEW rising ARM edge after veto release.
  lines=s.splitlines();q=next(l for l in lines if l.startswith('(symbol(lib_id "CutParts:Q940"'));j=next(i for i,l in enumerate(lines) if '(global_label "MOT_BLOCK"' in l and '148.59 114.3' in l);extras='\n'.join(lines[j-1:j+5]+[q]);extras=re.sub(r'(\((?:at|xy) )([\d.]+) ([\d.]+)',lambda m:m[1]+m[2]+' '+str(round(float(m[3])+246.38,4)),extras).replace('"Q940"','"Q945"').replace('"G9_EN12"','"MFAULT_N"');uid=lambda u:str(uuid.uuid5(uuid.NAMESPACE_URL,'mobile7/Q945/'+u));extras=re.sub(r'(?<=\(uuid )[0-9a-f-]+',lambda m:uid(m[0]),extras);s=s.rstrip()[:-1]+'\n'+extras+'\n)\n';extra_path='/'+sheet+'/'+uid('a9986796-f15a-50de-8a2d-872fa00b77f1');s=park_port.sch(s,root,sheet,dst);park_port.pcb(b,sheet,net,pt)
 (dst/(name+'.kicad_sch')).write_text(s);x=25+82*i;y=165;rt+=f'\n(sheet (at {x} {y})(size 61 18)(stroke(width 0)(type default))(fill(color 0 0 0 0))(uuid "{sheet}")(property "Sheetname" "{name}"(at {x} 164 0)(effects(font(size 1.6 1.6))(justify left bottom)))(property "Sheetfile" "{name}.kicad_sch"(at {x} 184 0)(effects(font(size 1.2 1.2))(justify left top)))(instances(project "tidyboard"(path "/{root}"(page "{11+i}")))))'
 cell=k.LoadBoard(str(folder/(name+'.kicad_pcb')));frozen=list(cell.GetFootprints())+list(cell.GetTracks())+list(cell.Zones());B=[]
 for obj in frozen:
  o=getattr(k,'Cast_to_'+type(obj).__name__)(obj.Duplicate(False) if isinstance(obj,(k.FOOTPRINT,k.ZONE)) else obj.Duplicate());o.SetParent(b);o.Rotate(pt(0,0),k.EDA_ANGLE(rot,k.DEGREES_T));o.Move(pt(*xy));b.Add(o)
  if name=='motor':grp.AddItem(o)
  if isinstance(o,k.FOOTPRINT):
   if name=='motor':
    if o.GetReference()=='U962':o.SetFPID(k.LIB_ID('Motor',mod))
    mpns={r['reference']:r['MPN'] for r in csv.DictReader((mot/'BOM.csv').open())};field=k.PCB_FIELD(o,k.FIELD_T_USER,'MPN');field.SetText(mpns[o.GetReference()]);field.SetVisible(False);field.SetLayer(k.F_Fab if o.GetLayer()==k.F_Cu else k.B_Fab);field.SetPosition(o.GetPosition());o.Add(field)
   if o.GetReference() in ('TP965','TP966','U940','U941'):o.FindPadByNumber('1').SetPinType('passive' if name=='motor' else 'power_out')
   if o.GetReference()=='TP949':o.SetValue('PARK_PROOF')
   o.SetPath(k.KIID_PATH('/'+sheet+str(obj.GetPath().AsString())));B.extend((p,obj.FindPadByNumber(p.GetNumber()).GetNetname()) for p in o.Pads())
  else:B.append((o,obj.GetNetname()))
 for obj,n in B:obj.SetNet(net(rename.get(n,n)))
q=k.Cast_to_FOOTPRINT(b.FindFootprintByReference('Q940').Duplicate(False));q.SetParent(b);b.Add(q);q.SetReference('Q945');q.SetPath(k.KIID_PATH(extra_path));q.SetPosition(pt(216,158));q.FindPadByNumber('3').SetNet(net('MFAULT_N'));rootp.write_text(rt+'\n)\n')
# Extension reference plane. Deliberate overlap with protected reference, no raw-side plane or charge bridge.
z=k.ZONE(b);z.SetNet(net('GND'));z.SetLayer(k.In1_Cu);z.SetPadConnection(k.ZONE_CONNECTION_FULL);z.SetLocalClearance(mm(.25));z.SetMinThickness(mm(.2));z.SetAssignedPriority(2);o=z.Outline();o.NewOutline()
for a in [(186.8,124.9),(216.8,124.9),(219.6,127.7),(219.6,190.8),(216.8,193.6),(186.8,193.6)]:o.Append(pt(*a))
b.Add(z)
for z in b.Zones():z.UnFill()
k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(bp),b)
