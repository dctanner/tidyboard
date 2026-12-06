"""Local mechanical 0.5mΩ trial, no edits to either existing article. Generate in fresh path INSIDE hardware/ for relative libraries. Independent compiled regulator release deliberately withheld."""
import os,re,sys,shutil,uuid,json,hashlib,subprocess,ctypes,tempfile,math
from pathlib import Path
import pcbnew as k
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt as edt
D=Path(__file__).resolve().parent;H=D.parents[1]/'hardware';src=H/'mobile7-candidate';dst=Path(sys.argv[1]).resolve();assert dst.parent==H and not dst.exists();dst.mkdir();bp=dst/'tidyboard.kicad_pcb';b=k.LoadBoard(str(src/bp.name));m=k.FromMM;pt=lambda x,y:k.VECTOR2I(m(float(x)),m(float(y)));xy=lambda p:(p.x/1e6,p.y/1e6);uid=lambda r:str(uuid.uuid5(uuid.NAMESPACE_URL,'mobile7-local/'+r));sk='maincut.kicad_sch'
for p in src.iterdir():
 if p.name in (sk,bp.name,'tidyboard.kicad_prl','README.md','sym-lib-table','firmware') or p.name.startswith('~'):continue
 if p.is_dir():shutil.copytree(p,dst/p.name)
 else:shutil.copyfile(p,dst/p.name)
(dst/'sym-lib-table').write_text((src/'sym-lib-table').read_text().rstrip()[:-1]+'(lib (name "Local5V")(type "KiCad")(uri "${KIPRJMOD}/Local5V.kicad_sym")(options "")(descr "")))\n');sheet=str(uuid.uuid5(uuid.NAMESPACE_URL,'mobile7/maincut'));root='c0ff6298-3bc0-45c7-9f5b-319c9f0b6639';s=(src/sk).read_text();s=re.sub(r'(?m)^\(symbol "CutParts:U941"[^\n]*\n','',s);s=re.sub(r'(?m)^\(symbol\(lib_id "CutParts:U941"[^\n]*\n','',s);start=s.index('(wire(pts(xy 151.13 52.07)');end=s.index('(wire(pts(xy 266.7 55.88)',start);s=s[:start]+s[end:];s=s.rstrip()[:-1];lib='';removed=[];old=b.FindFootprintByReference('U941');b.Remove(old);removed.append(old)
# Old remote power zones and terminal-bank connections are not part of the new designated current path. TP942/943 stay four-wire test taps on the source/load sides (no component spans them).
for z in list(b.Zones()):
 if z.GetNetname() in ('FIVE_IN','+5V') and z.GetBoundingBox().GetLeft()>m(190):b.Remove(z);removed.append(z)
for t in list(b.GetTracks()):
 a,c=xy(t.GetStart()),xy(t.GetEnd());n=t.GetNetname()
 if n in ('U941_KN','U941_KP','FIVE_I') or (n in ('+5V','FIVE_IN') and min(a[0],c[0])>=190.5 and max(a[0],c[0])<=194.6 and min(a[1],c[1])>=154 and max(a[1],c[1])<=172 and not (a==(193.75,156) or c==(193.75,156) or a==(193.75,170) or c==(193.75,170))):b.Remove(t);removed.append(t)
def net(n):
 v=b.FindNet(n)
 if not v:v=k.NETINFO_ITEM(b,n);b.Add(v)
 return v
# Real native pad numbers from TI INA240 PW and WSK2512 resistor drawing.
parts=[('U941','INA240A4PWR','INA240A4PWR','Package_SO:TSSOP-8_4.4x3mm_P0.65mm',(195.8,163),90,(163.83,63.5),['NC','IN+','IN-','GND','VS','REF2','REF1','OUT'],[None,'U941_KP','U941_KN','GND','G9_AON5','GND','GND','FIVE_I']),('R936','0.5m 1% four-wire','WSK2512L5000FEA','Resistor_SMD:R_Shunt_Vishay_WSK2512_6332Metric_T2.66mm',(142.625,139),270,(72.39,373.38),['I+','V+','V-','I-'],['FIVE_IN','U941_KP','U941_KN','+5V'])];fps={f.GetReference():f for f in b.GetFootprints()}
for r,val,mp,fp,pos,ang,(sx,sy),names,nets in parts:
 size=len(names)//2;pref=r[0];sym=f'(symbol "{r}"(pin_names(offset .635))(in_bom yes)(on_board yes)(property "Reference" "{pref}"(at 0 9 0)(effects(font(size 1 1))))(property "Value" "{val}"(at 0 7 0)(effects(font(size 1 1))))(symbol "{r}_0_1"(rectangle(start -9 {size*1.27})(end 9 {-size*1.27})(stroke(width .2)(type default))(fill(type none))))(symbol "{r}_1_1"';pins=[]
 for j,(pin,n) in enumerate(zip(names,nets)):
  side=1 if j>=size else -1;y=(size-1-2*(j%size))*1.27;kind='power_out' if r=='R936' and j==3 else 'output' if r=='U941' and j==7 else 'passive';sym+=f'(pin {kind} line(at {side*11.43:.2f} {y:.2f} {180 if side>0 else 0})(length 2.43)(name "{pin}"(effects(font(size 1 1))))(number "{j+1}"(effects(font(size 1 1)))))';pins.append((side,y,kind))
 sym+='))';lib+=sym+'\n';s=s.replace('(lib_symbols ','(lib_symbols '+sym.replace('"'+r+'"','"Local5V:'+r+'"',1)+'\n',1);s+=f'\n(symbol(lib_id "Local5V:{r}")(at {sx} {sy} 0)(unit 1)(in_bom yes)(on_board yes)(uuid {uid(r)})'
 for j,(key,v) in enumerate([('Reference',r),('Value',val),('Footprint',fp),('MPN',mp)]):s+=f'(property "{key}" "{v}"(at {sx} {sy-8+j*2:.2f} 0)(effects(font(size 1 1))'+('(hide yes)' if j>=2 else '')+'))'
 s+=f'(instances(project "tidyboard"(path "/{root}/{sheet}"(reference "{r}")(unit 1)))))\n';ln,fn=fp.split(':');f=k.FootprintLoad('/usr/share/kicad/footprints/'+ln+'.pretty',fn);f.SetFPID(k.LIB_ID(ln,fn));f.SetBoardOnly(False);b.Add(f);f.SetPath(k.KIID_PATH('/'+sheet+'/'+uid(r)));f.SetReference(r);f.SetValue(val);f.SetPosition(pt(*pos));f.SetOrientationDegrees(ang);f.Reference().SetVisible(False);f.Value().SetVisible(False);field=k.PCB_FIELD(f,k.FIELD_T_USER,'MPN');field.SetText(mp);field.SetVisible(False);field.SetPosition(f.GetPosition());f.Add(field);fps[r]=f
 for j,((side,y,kind),n) in enumerate(zip(pins,nets)):
  x=sx+side*11.43;yy=sy-y;ex=x+side*2.54;p=f.FindPadByNumber(str(j+1));p.SetPinFunction(names[j]);p.SetPinType(kind if n else 'passive+no_connect');p.SetNet(net(n or 'unconnected-(U941-NC-Pad1)'))
  if not n:s+=f'(no_connect(at {x:.2f} {yy:.2f})(uuid {uid(r+str(j)+"n")}))\n';continue
  s+=f'(wire(pts(xy {x:.2f} {yy:.2f})(xy {ex:.2f} {yy:.2f}))(stroke(width 0)(type default))(uuid {uid(r+str(j)+"w")}))\n(global_label "{n}"(shape passive)(at {ex:.2f} {yy:.2f} {180 if side<0 else 0})(effects(font(size .85 .85))(justify {"right" if side<0 else "left"}))(uuid {uid(r+str(j)+"l")}))\n'
(dst/sk).write_text(s+')\n');(dst/'Local5V.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator kicad_symbol_editor)'+lib+')\n');L=[k.F_Cu,k.In1_Cu,k.In2_Cu,k.In3_Cu,k.In4_Cu,k.B_Cu];rows=[]
# Two unrelated forward paths collide with the proposed new shunt. Keep their original endpoints, widths and no connectivity to the sense/force nets. Do not disturb USB differential traces.
for t in list(b.GetTracks()):
 a,c=xy(t.GetStart()),xy(t.GetEnd());n=t.GetNetname()
 if isinstance(t,k.PCB_VIA) and a==(143.71,143.29) and n=='+5V':b.Remove(t);removed.append(t);continue # one redundant via stitch; inspect full film partition
 if t.GetLayer()!=k.F_Cu or isinstance(t,k.PCB_VIA):continue
 if a in [(136.375,140.75),(134.38,142.94)] and n in ('SERVO_12V_SW','/battery/CHARGE_BAT'):
  rows.append((n,(*a,0),(*c,0),t.GetWidth()/1e6));b.Remove(t);removed.append(t)
# Two-plane local force supply. R936.4 already covers native +5V stitching. F.Cu source receives the PTH directly; add isolated local planes with genuine via bank if needed.
def zone(n,l,points,pri):
 z=k.ZONE(b);z.SetNet(net(n));z.SetLayer(l);z.SetPadConnection(k.ZONE_CONNECTION_FULL);z.SetLocalClearance(m(.22));z.SetMinThickness(m(.2));z.SetAssignedPriority(pri);o=z.Outline();o.NewOutline()
 for x,y in points:o.Append(m(x),m(y))
 b.Add(z)
zone('FIVE_IN',k.F_Cu,[(142.25,135.6),(143.8,134.2),(146.6,133.51),(148.1,133.51),(148.1,134.94),(144.2,137.95),(142.25,137.95)],955)
zone('+5V',k.F_Cu,[(140.9,139.8),(143.15,139.8),(143.15,143.2),(141.5,144.5),(140.7,143.9)],956)
# A direct buried source ligament, stitched to the physical top force land only. Refuse incursion into other nets. Native zone filler handles real cutouts.
zone('FIVE_IN',k.In3_Cu,[(141.8,134.8),(146,133.35),(148.25,133.35),(148.25,135),(143.9,138.3),(141.8,138.3)],957)
for n,cx,cy in [('FIVE_IN',143.26,136.52),('+5V',141.99,141.48)]:
 placed=[]
 for dd in [(0,0),(.80,0),(-.80,0),(0,.82),(0,-.82),(.52,.82),(-.52,.82),(.52,-.82),(-.52,-.82),(0,1.25),(0,-1.25)]:
  xx,yy=cx+dd[0],cy+dd[1];v=k.PCB_VIA(b);v.SetPosition(pt(xx,yy));v.SetViaType(k.VIATYPE_THROUGH);v.SetLayerPair(k.F_Cu,k.B_Cu);v.SetWidth(m(.65));v.SetDrill(m(.30));v.SetNet(net(n));sh=v.GetEffectiveShape(k.F_Cu);bad=False
  for t in b.GetTracks():
   if isinstance(t,k.PCB_VIA) and (t.GetPosition()-v.GetPosition()).EuclideanNorm()<m(.80):bad=True;break
   if t.GetNetname()!=n and sh.Collide(t.GetEffectiveShape(t.GetLayer()),m(.26)):bad=True;break
  if not bad:
   for f in b.GetFootprints():
    for p in f.Pads():
     if p.GetNetname()!=n and sh.Collide(p.GetEffectiveShape(p.GetLayer()),m(.26)):bad=True;break
    if bad:break
  if not bad:b.Add(v);placed.append([xx,yy])
 print('force via bank',n,placed,flush=True)
# Remove stubs from replaced U941 body circuit; recover every original remote signal at a known pad, not just matching text.
for t in list(b.GetTracks()):
 if isinstance(t,k.PCB_VIA):continue
 a,c=xy(t.GetStart()),xy(t.GetEnd());n=t.GetNetname()
 if n in ('GND','FIVE_I','G9_AON5') and any(abs(x-195.8)<3.1 and abs(y-163)<3.1 for x,y in (a,c)):
  b.Remove(t);removed.append(t)
# Reuse the already reviewed collision-grid router but not its original donor-cut placement/rows.
text=(D/'routes.py').read_text();common=text[text.index('step=.125'):text.index('# Padless remnant')];exec(common);[(trackobs(t)) for t in b.GetTracks()];rows=[('FIVE_IN','U500.4','R936.1',.85)]+rows;rows += [('U941_KP','R936.2','U941.2',.2),('U941_KN','R936.3','U941.3',.2),('FIVE_I','U941.8','R945.2',.2),('FIVE_I','R945.2','U942.11',.2),('G9_AON5','C941.1','U941.5',.2),('GND','U941.4','U941.6',.2),('GND','U941.6','U941.7',.2),('GND','U941.7','C941.2',.2)]
# Any missing short stitch is explicitly reported by DRC and solved before acceptance. No auto-rip high-speed traces.
engine=text[text.index('work=Path(tempfile.mkdtemp())'):text.index('b.BuildConnectivity();k.ZONE_FILLER')];engine=engine.replace('width/2+.2+.25','width/2+.20+.035').replace('diam/2+.35','diam/2+.42');delivery=bp.parent;exec(engine);b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(bp),b);(delivery/'routes.json').write_text(json.dumps(status,indent=1)+'\n');print(bp)
