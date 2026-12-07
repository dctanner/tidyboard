"""Add a surveyed real F500.2/C500.1 high-current launch. All currents remain downstream of F500."""
from pathlib import Path
import math,sys
import pcbnew as k
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'hardware/tidyboard/tools'));from clearance import Index,pt,layers
B=Path(sys.argv[1]);b=k.LoadBoard(str(B));ix=Index(b);n='BUCK_VIN';xy=lambda p:tuple(v/1e6 for v in p)
for ref,pnum in [('F500','2'),('C500','1')]:
 f=b.FindFootprintByReference(ref);pad=f.FindPadByNumber(pnum);a=xy(pad.GetPosition());count=0;L=f.GetLayer()
 for i,j in sorted(((i,j) for i in range(-22,23) for j in range(-22,23)),key=lambda v:v[0]**2+v[1]**2):
  q=(a[0]+i*.20,a[1]+j*.20)
  if any(math.dist(q,(x,y))<r+.15+.32 for x,y,r in ix.holes) or not all(ix.clear(n,l,.60,q,q,.21)for l in layers) or not ix.clear(n,L,.65,a,q,.21):continue
  v=k.PCB_VIA(b);v.SetPosition(pt(q));v.SetDrill(300000);v.SetWidth(600000);v.SetViaType(k.VIATYPE_THROUGH);b.Add(v);v.SetNet(b.FindNet(n));ix.insert(v)
  if not pad.HitTest(pt(q)):
   t=k.PCB_TRACK(b);t.SetStart(pt(a));t.SetEnd(pt(q));t.SetLayer(L);t.SetWidth(650000);b.Add(t);t.SetNet(b.FindNet(n));ix.insert(t)
  print(ref,q,flush=True);count+=1
  if count>=6:break
 assert count>=2,(ref,count)
k.SaveBoard(str(B),b)
