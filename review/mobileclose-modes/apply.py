"""Apply lane to a NEW copy of input project. Captures/MPNs and copper, not an imported standalone PCB."""
from pathlib import Path
import sys,uuid,shutil,re,csv,os,json
import pcbnew as k
from design import parts,changes
D=Path(__file__).resolve().parent;root=D.parents[1];src=Path(sys.argv[1]).resolve();dst=Path(sys.argv[2]).resolve();assert src!=dst and not dst.exists();shutil.copytree(src,dst);bp=dst/'tidyboard.kicad_pcb'
sys.path.append(str(root/'hardware/guard/tools'));import capture as dr
uid=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'mobile-close/modes/'+s));sheet=uid('sheet');rid='c0ff6298-3bc0-45c7-9f5b-319c9f0b6639'
for name in ['GuardSymbols.kicad_sym','guard.kicad_sch','compact.kicad_sch','CompactControl.kicad_sym','population.csv','delta-bom.csv']:
 f=dst/name;s=f.read_text();
 for ref,(old,new,m,n) in changes.items():
  if name.endswith('csv'):s=''.join(row.replace(old,new).replace(m,n) if row.startswith(ref+',') else row for row in s.splitlines(True))
  else:s=s.replace('"'+old+'"','"'+new+'"').replace(m,n)
 if name=='guard.kicad_sch':
  s=s.replace('(no_connect (at 41.91 95.25) (uuid "eb454135-9a61-554c-a56f-ce002fcb393a"))','(global_label "SUP_PG" (shape passive)(at 41.91 95.25 180)(effects(font(size .85 .85))(justify right))(uuid '+uid('pg')+'))');s=s.replace('"GND" (shape passive) (at 39.37 97.79','"SUP_OUT_DIV" (shape passive) (at 39.37 97.79')
 if name=='compact.kicad_sch':s=s.replace('(no_connect(at 100.33 27.94)(uuid 37155ea7-2314-51d3-8abc-d969c61d7a48))','(global_label "MC_CURRENT" (shape passive)(at 100.33 27.94 180)(effects(font(size .85 .85))(justify right))(uuid '+uid('mo')+'))')
 if name=='population.csv':s=re.sub(r'^(R918,[^\n]*?,fit,)retained,',r'\1replaced,',s,flags=re.M)
 if name=='delta-bom.csv' and '\nR918,' not in s:s=s.rstrip()+'\nR918,1.00k 0.1%,RT0603BRD071KL,Resistor_SMD:R_0603_1608Metric\n'
 f.write_text(s)
for table,line in [('sym-lib-table','(lib (name "Governor") (type "KiCad") (uri "${KIPRJMOD}/Governor.kicad_sym") (options "") (descr ""))'),('fp-lib-table','(lib (name "Package_QFP") (type "KiCad") (uri "${KICAD10_FOOTPRINT_DIR}/Package_QFP.pretty") (options "") (descr ""))\n(lib (name "Crystal") (type "KiCad") (uri "${KICAD10_FOOTPRINT_DIR}/Crystal.pretty") (options "") (descr ""))')]:
 f=dst/table;f.write_text(f.read_text().rstrip()[:-1]+'\n'+line+')\n')
f=dst/'tidyboard.kicad_sch';f.write_text(f.read_text().rstrip()[:-1]+f'(sheet(at 200 165)(size 61 18)(stroke(width 0)(type default))(fill(color 0 0 0 0))(uuid {sheet})(property "Sheetname" "governor"(at 200 164 0)(effects(font(size 1.6 1.6))(justify left bottom)))(property "Sheetfile" "governor.kicad_sch"(at 200 184 0)(effects(font(size 1.2 1.2))(justify left top)))(instances(project "tidyboard"(path "/{rid}"(page "18"))))))\n')
emb=[];lib=[];links=[];si=[]
for j,p in enumerate(parts):
 lid='Governor:'+p.ref;s,pos,h=dr.sym(p,lid);emb.append(s);lib.append(dr.sym(p,p.ref)[0]);x=76.2 if j==0 else round((55+((j-1)%5)*110)/1.27)*1.27;y=67.31 if j==0 else round((148+((j-1)//5)*37)/1.27)*1.27
 si.append(f'(symbol(lib_id "{lid}"){dr.at(x,y)}(unit 1)(in_bom {"no" if p.ref.startswith("TP") else "yes"})(on_board yes)(uuid {uid(p.ref)})'+dr.prop('Reference',p.ref,x,y-h-4.6)+dr.prop('Value',p.value,x,y-h-2.4)+dr.prop('Footprint',p.fp,x,y,True)+dr.prop('MPN',p.mpn,x,y,True)+f'(instances(project "tidyboard"(path "/{rid}/{sheet}"(reference "{p.ref}")(unit 1)))))')
 for (num,_,n,_),(dx,dy,sgn) in zip(p.pins,pos):
  X,Y=x+dx,y+dy;e=X+sgn*2.54;tag=p.ref+'.'+num
  if not n:links.append(f'(no_connect(at {dr.fmt(X)} {dr.fmt(Y)})(uuid {uid(tag+"nc")}))');continue
  links.append(f'(wire(pts(xy {dr.fmt(X)} {dr.fmt(Y)})(xy {dr.fmt(e)} {dr.fmt(Y)}))(stroke(width 0)(type default))(uuid {uid(tag+"w")}))(global_label "{n}"(shape passive){dr.at(e,Y,180 if sgn<0 else 0)}(effects(font(size .85 .85))(justify {"right" if sgn<0 else "left"}))(uuid {uid(tag+"l")}))')
(dst/'Governor.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator kicad_symbol_editor)\n'+'\n'.join(lib)+')\n');(dst/'governor.kicad_sch').write_text(f'(kicad_sch(version 20250114)(generator eeschema)(uuid {uid("sch")})(paper "A2")(lib_symbols '+'\n'.join(emb)+')\n'+'\n'.join(links+si)+')\n')
b=k.LoadBoard(str(bp));fps={f.GetReference():f for f in b.GetFootprints()};pt=lambda x,y:k.VECTOR2I(round(x*1e6),round(y*1e6));xy=lambda p:(p.x/1e6,p.y/1e6)
def net(n):
 t=b.FindNet(n)
 if not t:t=k.NETINFO_ITEM(b,n);b.Add(t)
 return t
for r,(old,new,m,n) in changes.items():
 f=fps[r];assert f.GetValue()==old,(r,f.GetValue(),old);f.SetValue(new)
 for field in f.GetFields():
  if field.GetText()==m:field.SetText(n)
for fref,num,n in [('U930','2','MC_CURRENT'),('U905','3','SUP_PG'),('U905','4','SUP_OUT_DIV')]:
 for p in fps[fref].Pads():
  if p.GetNumber()==num:p.SetNet(net(n));p.SetPinType(p.GetPinType().split('+')[0])
retained_handles=list(b.GetTracks())
for t in retained_handles:
 if t.GetNetname()=='G9_OV12':
  if isinstance(t,k.PCB_VIA) and xy(t.GetPosition())==(170.487,112.7066):t.SetPosition(pt(170.487,112.625));t.SetWidth(500000);t.SetDrill(250000);continue
  if not isinstance(t,k.PCB_VIA) and t.GetLayer()==k.In3_Cu:b.Remove(t);continue
  if xy(t.GetEnd())==(170.487,112.7066):t.SetEnd(pt(170.487,112.625));continue
 if ((171.412,113.775) in (xy(t.GetStart()),xy(t.GetEnd())) and t.GetNetname() in ('GND','SUP_OUT_DIV')) or (isinstance(t,k.PCB_VIA) and xy(t.GetPosition())==(171.512,113.275)):b.Remove(t)
# Clip only the east edge of existing controller tongue. No interference with U500/U635 domains.
for e in b.GetDrawings():
 if e.GetLayer()!=k.Edge_Cuts:continue
 for get,set_ in [(e.GetStart,e.SetStart),(e.GetEnd,e.SetEnd)]:
  x,y=xy(get());
  if x in (196.3,198.1):set_(pt(x+10.4,y))
# Four GND return/reference layers on new tongue, as on existing. No power-plane bypass.
for i,L in enumerate((k.In1_Cu,k.In4_Cu)):
 z=k.ZONE(b);z.SetNet(net('GND'));z.SetLayer(L);z.SetPadConnection(k.ZONE_CONNECTION_FULL);z.SetMinThickness(k.FromMM(.18));z.SetLocalClearance(k.FromMM(.22));z.SetAssignedPriority(732+i);z.Outline().NewOutline()
 for x,y in [(195,133.1),(208.45,133.1),(208.45,168.9),(195,168.9)]:z.Outline().Append(pt(x,y))
 b.Add(z)
for p in parts:
 nick,nm=p.fp.split(':');f=k.FootprintLoad(str(Path(os.environ.get('KICAD10_FOOTPRINT_DIR','/usr/share/kicad/footprints'))/(nick+'.pretty')),nm);assert f,p.fp;f.SetFPID(k.LIB_ID(nick,nm));f.SetReference(p.ref);f.SetValue(p.value);f.SetPosition(pt(*p.xy));f.SetOrientationDegrees(p.rot);f.SetPath(k.KIID_PATH('/'+sheet+'/'+uid(p.ref)));f.Reference().SetVisible(False);b.Add(f);fps[p.ref]=f
 f.SetField('MPN',p.mpn)
 for fld in f.GetFields():
  if fld.GetName()=='MPN':fld.SetVisible(False)
 if p.bot:f.Flip(f.GetPosition(),k.FLIP_DIRECTION_LEFT_RIGHT)
 for num,name,n,typ in p.pins:
  pad=f.FindPadByNumber(num);pad.SetNet(net(n or f'unconnected-({p.ref}-{name}-Pad{num})'));pad.SetPinType(typ if n else typ+'+no_connect');pad.SetPinFunction(name)
 # Courtyard hard alignment guide; do not count copper-only pads as fitted parts.
 with (dst/'population.csv').open('a') as o:csv.writer(o,lineterminator='\n').writerow([p.ref,p.mpn,p.value,'copper only' if p.ref.startswith('TP') else 'fit','added',p.fp,*p.xy,f.GetOrientationDegrees(),'B' if p.bot else 'F'])
 with (dst/'delta-bom.csv').open('a') as o:csv.writer(o,lineterminator='\n').writerow([p.ref,p.value,p.mpn,p.fp])
k.SaveBoard(str(bp),b)
if (D/'routes.json').exists():
 import copper;copper.apply(bp,D/'routes.json')
