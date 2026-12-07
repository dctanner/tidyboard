"""Transplant only the ECO delta into the selected compact native; never use power-board outline or compact an unrouted netlist. Run with KiCad 10 python."""
import argparse, csv, json, shutil, uuid, os
from pathlib import Path
import pcbnew as k
P=argparse.ArgumentParser();P.add_argument('layout',type=Path);P.add_argument('dst',type=Path);opt=P.parse_args(); dst=opt.dst; layout=opt.layout
R=Path(__file__).resolve().parents[2]; controls=R/'hardware'; power=controls/'compact-power';base=controls/'size25-six'; board='tidyboard.kicad_pcb';assert not dst.exists();shutil.copytree(layout,dst)
for name in ['CompactPower.kicad_sym','CompactPower.pretty','fp-lib-table','sym-lib-table','rail5.kicad_sch','usb31.kicad_sch','usb-argo.kicad_sch','usb-argo.kicad_sym','mechanical/RDG0025A-envelope.step','mechanical/VCD0009A-envelope.step']:
 s=power/name; (shutil.copytree if s.is_dir() else shutil.copyfile)(s,dst/name)
for name in ['README.md','bay-route.json','compact-moves.json','reinforced.json','legend-shifts.json']:(dst/name).unlink(missing_ok=True)
a,d,b=[k.LoadBoard(str(v/board)) for v in (base,power,layout)]
uid=lambda t:t.m_Uuid.AsString(); group=lambda its:{uid(t):t for t in its}; refs=lambda br:{f.GetReference():f for f in br.GetFootprints()};A,D,B=map(refs,(a,d,b));T,E,C=map(lambda br:group(br.GetTracks()),(a,d,b)); Z=group(a.Zones()); new={r for r in D if r not in A or uid(A[r])!=uid(D[r])}; p=lambda xy:k.VECTOR2I(*xy); pos=lambda r:B[r].GetPosition()-A[r].GetPosition(); shift={r:pos(r) for r in ('U500','U22','C530','F500','J530')}; shift['U508']=pos('C603');
for r in ['U500','C530']:
 if os.getenv(r):shift[r]=p(tuple(round(1e6*float(q)) for q in os.environ[r].split(',')))
shfp={r:shift['C530' if r=='C530' else 'U22' if r in ['R506','R507'] else 'U508' if r in ['U508','C508','C509','R508','R509'] else 'U500'] for r in new}; nearest={}; dead=[]
def rm(t):
 g=t.GetParentGroup()
 if g:g.RemoveItem(t)
 b.Remove(t);dead.append(t)
def net(n):
 v=b.FindNet(n)
 if v is None:v=k.NETINFO_ITEM(b,n);b.Add(v)
 return v
def register(pt,v):nearest[tuple(pt)]=v
for r in sorted(D):
 f=D[r]; replacement=r in new
 if replacement:
  if r in B:rm(B[r]);del B[r]
  newf=k.FOOTPRINT(f);newf.SetUuid(f.m_Uuid);newf.Move(shfp[r]);b.Add(newf);B[r]=newf
 for pd in f.Pads():
  if not pd.GetNumber():continue
  bp=B[r].FindPadByNumber(pd.GetNumber());bp.SetNet(net(pd.GetNetname()));register(pd.GetPosition(),bp.GetPosition()-pd.GetPosition())
for u,t in T.items():
 if u not in E:
  for i in range(30):
   key=u if i==0 else str(uuid.uuid5(uuid.NAMESPACE_URL,f'compact-first/{u}/{i}'))
   if key in C:rm(C.pop(key))
 elif u in C:
  tc=C[u];q=E[u];register(t.GetStart(),tc.GetStart()-t.GetStart());end=tc.GetEnd()
  for i in range(1,30):
   key=str(uuid.uuid5(uuid.NAMESPACE_URL,f'compact-first/{u}/{i}'))
   if key in C:end=C[key].GetEnd()
  register(t.GetEnd(),end-t.GetEnd());
  if q.GetNetname()!=t.GetNetname():tc.SetNet(net(q.GetNetname()))
def delta(pt):
 if tuple(pt) in nearest:return nearest[tuple(pt)]
 x,y=pt.x/1e6,pt.y/1e6
 if x>165 and y<115:return shift['C530']
 if x<139:return shift['U22']
 if y<117:return shift['U508']
 if y<125:return shift['F500']
 return shift['U500']
for u,t in E.items():
 if u in T:continue
 item=t.Duplicate();item.SetUuid(t.m_Uuid);pa,pb=t.GetStart(),t.GetEnd();item.SetStart(pa+delta(pa));item.SetEnd(pb+delta(pb));b.Add(item);item.SetNet(net(t.GetNetname()))
for z in d.Zones():
 if uid(z) in Z:continue
 item=k.ZONE(z);item.SetUuid(z.m_Uuid);item.UnFill();item.Move(delta(z.GetPosition()));b.Add(item);item.SetNet(net(z.GetNetname()))
k.SaveBoard(str(dst/board),b)
with (power/'delta-parts.csv').open() as fp, (dst/'delta-parts.csv').open('w') as out:
 rows=csv.DictReader(fp);w=csv.DictWriter(out,fieldnames=rows.fieldnames,lineterminator='\n');w.writeheader()
 for row in rows:
  po=B[row['ref']].GetPosition();row.update(x_mm=po.x/1e6,y_mm=po.y/1e6);w.writerow(row)
print('Rigid footprint offsets in mm:',{r:tuple(i/1e6 for i in v) for r,v in shift.items()})
