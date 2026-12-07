"""Regenerate the isolated dual VCONN feed on the packed bay copper at 1d00925.
Run from repo root with KiCad10 and pass a separate disk-backed work directory.
"""
import csv,math,os,shutil,subprocess,sys,uuid
from pathlib import Path
from types import SimpleNamespace
import pcbnew as k
R=Path.cwd(); D=R/'hardware/compact-first-bay'; W=Path(sys.argv[1]).resolve(); W.mkdir(parents=True,exist_ok=True);P='hardware/compact-first-bay/';src=lambda f:subprocess.check_output(['git','show','1d00925:'+P+f]);
for s in ('kicad_pro','kicad_dru','kicad_pcb'):(W/('tidyboard.'+s)).write_bytes(src('tidyboard.'+s))
sys.path[:0]=[str(R/'hardware/tidyboard/tools'),str(R/'hardware/guard/tools')];from clearance import Index,pt,box,layers
import capture as dr
root='c0ff6298-3bc0-45c7-9f5b-319c9f0b6639';sheet='3c669f05-3f95-54f3-a93c-d0663cad27b0';uid=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'hybrid-dual-vconn/'+s));V='+5V';G='GND';C='CC_BIAS';FBN='CC_BIAS_FB';A='Resistor_SMD:R_0402_1005Metric';B='Capacitor_SMD:C_0402_1005Metric';C8='Capacitor_SMD:C_0805_2012Metric';C12='Capacitor_SMD:C_1206_3216Metric';corner=R/'hardware/compact-power';L=D/'Bias.pretty';L.mkdir(exist_ok=True);shutil.copyfile(corner/'CompactPower.pretty/VCD0009A.kicad_mod',L/'VCD0009A.kicad_mod');shutil.copyfile(corner/'mechanical/VCD0009A-envelope.step',D/'mechanical/VCD0009A-envelope.step');
parts=[]
def add(r,val,fp,mpn,xy,ang,pins,side='F'):parts.append(SimpleNamespace(ref=r,value=val,fp=fp,mpn=mpn,xy=xy,ang=ang,pins=pins,side=side))
def two(r,val,fp,mpn,xy,ang,n1,n2,side='F'):add(r,val,fp,mpn,xy,ang,[('1','1',n1,'passive'),('2','2',n2,'passive')],side)
add('U508','TPSM81033VCDR','Bias:VCD0009A','TPSM81033VCDR',(146.2,111.45),0,[(str(i),n,n0,'power_out' if i==7 else 'passive') for i,(n,n0) in enumerate(zip('PVIN GND EN MODE PG FB VOUT AVIN SW'.split(),[V,G,V,V,None,FBN,C,V,None]),1)])
two('R508','78.7k 0.1%',A,'RT0402BRD0778K7L',(147,114.05),180,C,FBN);two('R509','10.0k 0.1%',A,'RT0402BRD0710KL',(144.9,114.05),180,FBN,G);two('C508','10u 16V X5R',C8,'GRM21BR61C106KE15L',(143,111.3),-90,V,G);two('C509','10u 16V X7R',C12,'GRM31CR71C106KA12L',(149.35,111.4),-90,C,G);two('C546','22u 25V X5R',C12,'GRM31CR61E226KE15L',(118.2,112.8),0,C,G);two('C547','100n 25V X7R',B,'GRM155R71E104KE14D',(175,123.7),90,C,G)
for t,lib in [('sym','Bias.kicad_sym'),('fp','Bias.pretty')]:
 f=t+'-lib-table';(D/f).write_text(src(f).decode().rstrip()[:-1]+f'\n(lib (name "Bias") (type "KiCad") (uri "${{KIPRJMOD}}/{lib}") (options "") (descr "")))\n')
old=src('rail5.kicad_sch').decode().rstrip();pos=old.index('\n(text');emb=[];lib=[];lines=[]
for i,p in enumerate(parts):
 lid='Bias:'+p.ref;s,pp,h=dr.sym(p,lid);emb.append(s);lib.append(dr.sym(p,p.ref)[0]);x=round((55+85*(i%4))/1.27)*1.27;y=180.34+38.1*(i//4);lines.append(f'(symbol(lib_id "{lid}"){dr.at(x,y)}(unit 1)(in_bom yes)(on_board yes)(uuid {uid(p.ref)})'+dr.prop('Reference',p.ref,x,y-h-4.6)+dr.prop('Value',p.value,x,y-h-2.4)+dr.prop('Footprint',p.fp,x,y,True)+f'(instances(project "tidyboard"(path "/{root}/{sheet}"(reference "{p.ref}")(unit 1)))))')
 for (num,_,n,_),(dx,dy,sgn) in zip(p.pins,pp):
  a,b=x+dx,y+dy;e=a+sgn*2.54;t=p.ref+num
  if not n:lines.append(f'(no_connect(at {dr.fmt(a)} {dr.fmt(b)})(uuid {uid(t+"nc")}))');continue
  lines.append(f'(wire(pts(xy {dr.fmt(a)} {dr.fmt(b)})(xy {dr.fmt(e)} {dr.fmt(b)}))(stroke(width 0)(type default))(uuid {uid(t+"w")}))(global_label "{n}"(shape passive){dr.at(e,b,180 if sgn<0 else 0)}(effects(font(size .85 .85))(justify {"right" if sgn<0 else "left"}))(uuid {uid(t+"l")}))')
(D/'rail5.kicad_sch').write_text(old[:pos-1]+'\n'+'\n'.join(emb)+')'+old[pos:-1]+'\n'+'\n'.join(lines)+')\n');(D/'Bias.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator kicad_symbol_editor)\n'+'\n'.join(lib)+')\n')
for fn,where in [('usb31.kicad_sch',['67.31 11.43','27.94 41.91']),('usb-argo.kicad_sch',['45.72 55.88','139.7 185.42','231.14 185.42','322.58 200.66'])]:
 ls=src(fn).decode().splitlines();count=0
 for i,l in enumerate(ls):
  if l.startswith('(global_label "+5V"') and any('(at '+w+' 180)' in l for w in where):ls[i]=l.replace('"+5V"','"'+C+'"');count+=1
 assert count==len(where);(D/fn).write_text('\n'.join(ls)+'\n')
b=k.LoadBoard(str(W/'tidyboard.kicad_pcb'));xy=lambda p:tuple(round(n/1e6,6) for n in p);F=k.F_Cu;Bc=k.B_Cu;L2=k.In2_Cu;L3=k.In3_Cu;oldF={f.GetReference():f for f in b.GetFootprints()};loc=lambda r,i:xy(b.FindFootprintByReference(r).FindPadByNumber(str(i)).GetPosition());trash=[]
def rm(t):
 g=t.GetParentGroup();
 if g:g.RemoveItem(t)
 b.Remove(t);trash.append(t)
def net(n):
 q=b.FindNet(n)
 if q is None:q=k.NETINFO_ITEM(b,n);b.Add(q)
 return q
for r,i in [('U22',30),('C602',1),('R48',1),('R601',1),('R602',1),('U530',4)]:oldF[r].FindPadByNumber(str(i)).SetNet(net(C))
oldvia={(115.784,116.18),(113.774,118.485),(118.184,115.8)};east=loc('U530',4);eastvia=(175.027,122.32)
for t in list(b.GetTracks()):
 a,c=xy(t.GetStart()),xy(t.GetEnd());n=t.GetNetname()
 if n!=V:continue
 if (116.384,120.95) in (a,c):rm(t);continue
 if isinstance(t,k.PCB_VIA) and a in oldvia or t.GetLayer()==Bc and 113<=a[0]<116 and 115<a[1]<=123.15:t.SetNet(net(C));continue
 if east in (a,c) and t.GetLayer()==F:
  if eastvia in (a,c):t.SetNet(net(C));t.SetWidth(240000)
  else:rm(t)
 elif isinstance(t,k.PCB_VIA) and a==eastvia:t.SetNet(net(C))
 elif t.GetLayer()==L3 and (math.dist(a,eastvia)<.5 or math.dist(c,eastvia)<.5):rm(t)
 elif t.GetLayer()==F and math.dist(a,(175.527,122.4024))<.02:t.SetWidth(220000);t.SetStart(pt((175.72,122.4024)))
 elif t.GetLayer()==F and math.dist(c,(175.527,122.4024))<.02:t.SetEnd(pt((175.72,122.4024)))
 elif t.GetLayer()==F and math.dist(a,(174.02582,124.025))<.02:t.SetWidth(500000)
ix=Index(b);existing=list(oldF.values());positions={};removed=[]
for p in parts:
 nick,nm=p.fp.split(':');f=k.FootprintLoad(str(L if nick=='Bias' else Path(os.environ['KICAD10_FOOTPRINT_DIR'])/(nick+'.pretty')),nm);f.SetFPID(k.LIB_ID(nick,nm));f.SetReference(p.ref);f.SetValue(p.value);b.Add(f);f.SetPath(k.KIID_PATH('/'+sheet+'/'+uid(p.ref)));f.SetOrientationDegrees(p.ang);f.Reference().SetVisible(False)
 for i,name,n,ty in p.pins:
  pad=f.FindPadByNumber(i);pad.SetNet(net(n or f'unconnected-({p.ref}-{name}-Pad{i})'));pad.SetPinType(ty);pad.SetPinFunction(name)
 def valid():
  cy=f.GetCourtyard(F).BBox();cy.Inflate(90000)
  if any(cy.Intersects(q.GetCourtyard(F).BBox()) for q in existing if q.GetReference()!='MODULE1' and q.GetLayer()==F and q.GetCourtyard(F).OutlineCount()):return False
  for pd in f.Pads():
   sh=pd.GetEffectiveShape(F);bb=sh.BBox();bb.Inflate(230000)
   for i,j in box(bb.GetLeft()/1e6,bb.GetTop()/1e6,bb.GetRight()/1e6,bb.GetBottom()/1e6):
    if any(nn!=pd.GetNetname() and sh.Collide(other,220000) for nn,other in ix.tiles[F,i,j]):return False
  return True
 for _,dx,dy in sorted((i*i+j*j,i,j)for i in range(-28,29)for j in range(-28,29)):
  f.SetPosition(pt((p.xy[0]+.25*dx,p.xy[1]+.25*dy)))
  if valid():break
 else:raise ValueError(p.ref)
 existing.append(f);positions[p.ref]=xy(f.GetPosition());print('place',p.ref,positions[p.ref],flush=True)
 for pd in f.Pads():ix.insert(pd)
with (D/'bias-parts.csv').open('w') as h:
 w=csv.writer(h);w.writerow(['ref','mpn','value','footprint','x_mm','y_mm','side','angle_deg']);w.writerows([[p.ref,p.mpn,p.value,p.fp,*positions[p.ref],p.side,p.ang]for p in parts])
exec((Path(__file__).parent/'route.py').read_text());b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(D/'tidyboard.kicad_pcb'),b)
