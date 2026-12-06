"""Generate isolated fc8a07c5 power article. Run only from repository root in KiCad 10 environment."""
from pathlib import Path
import csv, hashlib, os, sys, math, uuid, types
import gc
sys.excepthook=sys.__excepthook__;gc.disable()
import pcbnew as k
R=Path(__file__).resolve().parents[2]; base=R/'hardware/size25-six'; dst=R/'hardware/compact-power';lib=dst/'CompactPower.pretty';lib.mkdir(exist_ok=True); bp=dst/'tidyboard.kicad_pcb'
sys.path.insert(0,str(R/'hardware/guard/tools'));import capture as dr
sys.path.insert(0,str(R/'hardware/tidyboard/tools'));from clearance import Index,pt,layers
uid=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'compact-power/rdg/'+s)); root='c0ff6298-3bc0-45c7-9f5b-319c9f0b6639'; sheet='3c669f05-3f95-54f3-a93c-d0663cad27b0';G='GND';V='+5V';I='BUCK_VIN';SP='SYS_SENSE_P';SN='SYS_SENSE_N';FB='SYS_FB';M='SYS_MSEL';S='SYS_FSEL';X,Y=148.65,131.6
# RDG0025A 4226094/A, pp.38-39. Adjacent electrically common exposed leads share the full metal pattern.
head='(footprint "RDG0025A" (version 20241229)(generator pcbnew)(layer "F.Cu")(attr smd)'; stroke='(stroke(width .05)(type default))';lay=lambda l:f'(layer "F.{l}")'
fp=head+'(property "Reference" "REF**" (at 0 -4.2)(layer "F.SilkS")(effects(font(size .7 .7)(thickness .12))))(property "Value" "RDG0025A" (at 0 4.2)(layer "F.Fab")(effects(font(size .7 .7)(thickness .12))))'
for l,x,y in [('Fab',3.25,3.75),('CrtYd',3.73,4.05)]:fp+=f'(fp_rect(start {-x} {-y})(end {x} {y}){stroke}(fill none){lay(l)})'
fp+='(fp_circle(center -3.2 -3.6)(end -3.10 -3.6)'+stroke+'(fill solid)(layer "F.SilkS"))';
def pad(n,x,y,w,h,ep=False):return f'(pad "{n}" smd rect (at {x} {y})(size {w} {h})(layers "F.Cu" "F.Mask"'+('' if ep else ' "F.Paste"')+'))'
for i in range(1,21):
 j=i if i<11 else 21-i;sgn=-1 if i<11 else 1;y={1:-3.075,10:3.075}.get(j,-2.275+.65*(j-2));ep=j in (1,10);fp+=pad(i,sgn*(2.75 if ep else 3.025),y,1.4 if ep else .85,.5 if ep else .35)
for i,x,y,w,h in [(21,-.6,-1.92,1.2,2.52),(22,.6,-1.92,1.2,2.52),(23,0,0,1.8,.51),(24,-.6,1.92,1.2,2.52),(25,.6,1.92,1.2,2.52)]:fp+=pad(i,x,y,w,h,True)
for x in [-.6,.6]:
 for y in [-2.55,-1.28,1.28,2.55]:fp+=f'(pad "" smd rect(at {x} {y})(size .9 .96)(layers "F.Paste"))'
for x in [-.45,.45]:fp+=f'(pad "" smd rect(at {x} 0)(size .6 .51)(layers "F.Paste"))'
fp+='(model "${KIPRJMOD}/mechanical/RDG0025A-envelope.step"(offset(xyz 0 0 0))(scale(xyz 1 1 1))(rotate(xyz 0 0 0))))\n';(lib/'RDG0025A.kicad_mod').write_text(fp)
parts=[]; A='Resistor_SMD:R_0402_1005Metric'; B='Capacitor_SMD:C_0402_1005Metric'; C='Capacitor_SMD:C_1206_3216Metric'; D='Capacitor_SMD:C_1210_3225Metric'; names='VOUT FB GOSNS AGND BP5 VIN VIN PGND PGND SW BOOT PGND PGND VIN VIN EN PG FSEL MSEL VOUT PGND PGND VIN PGND PGND'.split();nets=[V,FB,SN,G,None,I,I,G,G,None,None,G,G,I,I,None,None,S,M,V,G,G,I,G,G];
def add(r,val,fp,pins,x,y,rot=0,side='B',mpn=''):
 parts.append(types.SimpleNamespace(ref=r,value=val,fp=fp,pins=pins,xy=(x,y),rot=rot,side=side,mpn=mpn or val))
add('U500','TPSM843A22RDGR','CompactPower:RDG0025A',[(str(i),n,net,'power_out' if i==1 else 'passive')for i,(n,net) in enumerate(zip(names,nets),1)],X,Y)
def two(r,v,fp,p,n,x,y,rot=0,side='B',mpn=''):add(r,v,fp,[('1','1',p,'passive'),('2','2',n,'passive')],x,y,rot,side,mpn)
for sign,i in [(-1,0),(1,1)]:
 two('C'+str(500+2*i),'22u 25V X5R',C,I,G,X+sign*5.80,Y-3.35,180 if sign<0 else 0,mpn='GRM31CR61E226KE15L');two('C'+str(504+i),'100n 25V X7R',B,I,G,X+sign*4.25,Y-.99,90,mpn='GRM155R71E104KE14D');two('C'+str(501+2*i),'100u 10V X5R',D,V,G,X+sign*2.8,Y+6.05,0 if i==0 else 180,mpn='GRM32ER61A107ME20L')
# 13.7k/1.50k sets 5.06667V at load, LOWER than old 5.068V nominal.
for r,v,p,n,x,y,a,m in [('R500','13.7k 0.05%',SP,FB,-5.1,2.7,0,'RG1005P-1372-W-T5'),('R501','1.50k 0.05%',FB,SN,-5.1,1.55,180,'RG1005P-1501-W-T5'),('R502','11.8k 1%',S,G,5.4,1.6,0,'RC0402FR-0711K8L'),('R503','18.2k 1%',M,G,5.4,2.65,0,'RC0402FR-0718K2L'),('R504','47R',V,SP,-5.1,3.8,0,'RC0402FR-0747RL'),('R505','47R',SN,G,-6.95,1.95,90,'RC0402FR-0747RL')]:two(r,v,A,p,n,X+x,Y+y,a,mpn=m)
# Remote link lands attach through vias at the U22 supply/decoupler. 47 ohm local defaults constrain open sense.
two('R506','0R sense',A,V,SP,129.25,116.90,0,'F','RC0402JR-070RL');two('R507','0R sense',A,G,SN,129.25,114.00,0,'F','RC0402JR-070RL')
exec((Path(__file__).parent/'boost.py').read_text())
for tp,name,uri in [('sym','CompactPower','CompactPower.kicad_sym'),('fp','CompactPower','CompactPower.pretty')]:
 f=tp+'-lib-table';(dst/f).write_text((base/f).read_text().rstrip()[:-1]+f'\n(lib (name "{name}") (type "KiCad") (uri "${{KIPRJMOD}}/{uri}") (options "") (descr "")))\n')
old=(base/'rail5.kicad_sch').read_text().splitlines();out=old[:6];out[5]=out[5][:-1];syms=[]; links=[]; sl=[]
for i,p in enumerate(parts):
 lid='CompactPower:'+p.ref;s,pos,h=dr.sym(p,lid);out.append(s);sl.append(dr.sym(p,p.ref)[0]);x,y=(85.09,69.85) if i==0 else (45.72+91.44*((i-1)%4),170.18+20.32*((i-1)//4));syms.append(f'(symbol(lib_id "{lid}") {dr.at(x,y)}(unit 1)(in_bom yes)(on_board yes)(uuid {uid(p.ref)})'+dr.prop('Reference',p.ref,x,y-h-4.6)+dr.prop('Value',p.value,x,y-h-2.4)+dr.prop('Footprint',p.fp,x,y,True)+f'(instances(project "tidyboard"(path "/{root}/{sheet}"(reference "{p.ref}")(unit 1)))))');
 for (num,_,net,_),(dx,dy,sgn) in zip(p.pins,pos):
  a,b=x+dx,y+dy;e=a+sgn*2.54;t=p.ref+num
  if not net:links.append(f'(no_connect(at {dr.fmt(a)} {dr.fmt(b)})(uuid {uid(t+"nc")}))');continue
  links.append(f'(wire(pts(xy {dr.fmt(a)} {dr.fmt(b)})(xy {dr.fmt(e)} {dr.fmt(b)}))(stroke(width 0)(type default))(uuid {uid(t+"w")}))(global_label "{net}"(shape passive){dr.at(e,b,180 if sgn<0 else 0)}(effects(font(size .85 .85))(justify {"right" if sgn<0 else "left"}))(uuid {uid(t+"l")}))')
out+=[')',old[6].replace('5.07 V common rail','5.067 V remote-sensed SYS; SS CC-only 5.322 V; DO NOT BUILD'),old[7].replace('Positive-logic U500 runs with ON open.','Remote sense at SS host; local 47R open-sense defaults.')] + old[17:21]+old[33:39]+[s.rstrip() for s in old[39:] if s.startswith('(symbol (lib_id "rail5:F500"') or s.startswith('(symbol (lib_id "rail5:TP')];out[-1]=out[-1][:-1];out+=links+syms+[')'];(dst/'rail5.kicad_sch').write_text('\n'.join(out)+'\n');(dst/'CompactPower.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator kicad_symbol_editor)\n'+'\n'.join(sl)+')\n');
b=k.LoadBoard(str(base/'tidyboard.kicad_pcb'));xy=lambda p:(round(p.x/1e6,6),round(p.y/1e6,6)); m=k.FromMM; Bc=k.B_Cu;F=k.F_Cu
removed=[]
def rm(t):
 grp=t.GetParentGroup()
 if grp:grp.RemoveItem(t)
 b.Remove(t);removed.append(t)
for f in list(b.GetFootprints()):
 if f.GetReference() in ('U500','C500','C501','R500'):rm(f)
for t in list(b.GetTracks()):
 a,c=xy(t.GetStart()),xy(t.GetEnd());n=t.GetNetname()
 if n=='TRIM5' or (not isinstance(t,k.PCB_VIA) and t.GetLayer()==Bc and (n==I and max(a[1],c[1])>126.83 or n==V and (a[1]==134.225 or c[1]==134.225) or n==G and 143<min(a[0],c[0])<155.1 and min(a[1],c[1])>127 and max(a[1],c[1])<139.11 and max(a[0],c[0])<157.42)):rm(t)
boostnet=k.NETINFO_ITEM(b,VC);b.Add(boostnet)
for r,j in [('U22',30),('C602',1),('R48',1),('R601',1),('R602',1)]:b.FindFootprintByReference(r).FindPadByNumber(str(j)).SetNet(boostnet)
oldvia={(115.784,116.18),(113.774,118.485),(116.384,120.95),(118.184,115.8)}
for t in list(b.GetTracks()):
 if t.GetNetname()==V and (116.384,120.95) in (xy(t.GetStart()),xy(t.GetEnd())):rm(t);continue
 if t.GetNetname()==V and (isinstance(t,k.PCB_VIA) and xy(t.GetStart()) in oldvia or t.GetLayer()==Bc and 113<=xy(t.GetStart())[0]<116 and 115<xy(t.GetStart())[1]<=123.15):t.SetNet(boostnet)
from clearance import box as tiles
ix0=Index(b);existing=[f for f in b.GetFootprints() if f.GetReference()!='MODULE1']; positions={}
for p in parts:
 nick,nm=p.fp.split(':');f=k.FootprintLoad(str(lib if nick=='CompactPower' else Path(os.environ['KICAD10_FOOTPRINT_DIR'])/(nick+'.pretty')),nm);f.SetFPID(k.LIB_ID(nick,nm));f.SetReference(p.ref);f.SetValue(p.value);f.SetPosition(pt(p.xy));b.Add(f)
 if p.side=='B':f.Flip(f.GetPosition(),k.FLIP_DIRECTION_TOP_BOTTOM)
 f.SetOrientationDegrees(p.rot);f.SetPath(k.KIID_PATH('/'+sheet+'/'+uid(p.ref)));f.Reference().SetVisible(False)
 for num,name,n,typ in p.pins:
  pd=f.FindPadByNumber(num);nn=n or f'unconnected-({p.ref}-{name}-Pad{num})';t=b.FindNet(nn)
  if t is None:t=k.NETINFO_ITEM(b,nn);b.Add(t)
  pd.SetNet(t);pd.SetPinType(typ);pd.SetPinFunction(name)
 L=f.GetLayer();rr=.25;maxstep=32 if p.ref!='U500' else 12
 def okay():
  cy=f.GetCourtyard(L).BBox();cy.Inflate(m(.08))
  if any(cy.Intersects(q.GetCourtyard(L).BBox()) for q in existing if q.GetLayer()==L and q.GetCourtyard(L).OutlineCount()):return False
  for pd in f.Pads():
   sh=pd.GetEffectiveShape(L);bb=sh.BBox();bb.Inflate(m(.23));n=pd.GetNetname()
   for i,j in tiles(bb.GetLeft()/1e6,bb.GetTop()/1e6,bb.GetRight()/1e6,bb.GetBottom()/1e6):
    if any(nn!=n and sh.Collide(other,m(.22)) for nn,other in ix0.tiles[L,i,j]):return False
  return True
 for _,dx,dy in sorted((i*i+j*j,i,j)for i in range(-maxstep,maxstep+1)for j in range(-maxstep,maxstep+1)):
  f.SetPosition(pt((p.xy[0]+rr*dx,p.xy[1]+rr*dy)))
  if okay():break
 else:raise RuntimeError('No placement '+p.ref)
 p.xy=xy(f.GetPosition());positions[p.ref]=p.xy;existing.append(f)
 for pd in f.Pads():ix0.insert(pd)
with (dst/'delta-parts.csv').open('w') as h:
 w=csv.writer(h);w.writerow(['ref','mpn','value','footprint','x_mm','y_mm','side','angle_deg']);w.writerows([[p.ref,p.mpn,p.value,p.fp,*p.xy,p.side,p.rot]for p in parts])
exec((Path(__file__).parent/'route.py').read_text());k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(bp),b)
