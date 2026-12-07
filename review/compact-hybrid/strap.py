"""Route parallel low-ohmic contact/drain legs on existing copper layers. Keep both middle reference planes intact. Recheck foil islands, negative Kelvin connection, DRC and FEM before using."""
from pathlib import Path
import sys,math
import pcbnew as k
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'hardware/tidyboard/tools'));from clearance import Index,pt,layers
B=Path(sys.argv[1]);b=k.LoadBoard(str(B));F={f.GetReference():f for f in b.GetFootprints()};ix=Index(b);P=lambda r,n:tuple(v/1e6 for v in F[r].FindPadByNumber(str(n)).GetPosition());
def route(n,a,c,l,w):
 try:pp=ix.path(n,l,w,a,c,.45,3.5)
 except ValueError:return False
 if sum(math.dist(x,y)for x,y in zip(pp,pp[1:]))>1.7*math.dist(a,c):return False
 for aa,cc in zip(pp,pp[1:]):
  if aa==cc:continue
  t=k.PCB_TRACK(b);t.SetStart(pt(aa));t.SetEnd(pt(cc));t.SetLayer(l);t.SetWidth(round(w*1e6));b.Add(t);t.SetNet(b.FindNet(n));ix.insert(t)
 print(n,l,w,pp,flush=True);return True
for n,a,c in [('/battery/RUN',P('K301',12),P('Q301',3)),('/battery/FET_D',P('Q201',2),P('Q202',2)),('/battery/HARNESS_FUSED_POS',P('J201',2),P('K301',11))]:
 for l in (k.F_Cu,k.B_Cu,k.In3_Cu):
  for w in [2.4,1.8,1.2,.85,.60]:
   if route(n,a,c,l,w):break
# Additional relief around the actual throw's two through pins on a non-reference foil.
for l in (k.In2_Cu,k.F_Cu):
 z=k.ZONE(b);z.SetNet(b.FindNet('/battery/RUN'));z.SetLayer(l);z.SetPadConnection(k.ZONE_CONNECTION_FULL);z.SetMinThickness(200000);z.SetLocalClearance(260000);z.SetAssignedPriority(205);o=z.Outline();o.NewOutline()
 for q in [(152.2,167.1),(153.1,166.1),(162.6,166.1),(163.6,167.1),(163.6,172.8),(152.2,172.8)]:o.Append(pt(q))
 b.Add(z)
k.SaveBoard(str(B),b)
