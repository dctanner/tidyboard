"""Close two CAM-detected isolated terminals, widen the actual run contact's path and provide extra local relay/return spreading on In3. No connectivity exemption."""
import sys,math,collections
from pathlib import Path
import pcbnew as k
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'hardware/tidyboard/tools'));from clearance import Index,pt,layers
B=Path(sys.argv[1]);b=k.LoadBoard(str(B));ix=Index(b);fs={f.GetReference():f for f in b.GetFootprints()};xy=lambda p:tuple(v/1e6 for v in p);P=lambda r,i:xy(fs[r].FindPadByNumber(str(i)).GetPosition());
def wire(n,l,w,a,c):
 assert a!=c
 pp=ix.path(n,l,w,a,c,.13,5)
 for aa,cc in zip(pp,pp[1:]):
  if aa==cc:continue
  t=k.PCB_TRACK(b);t.SetLayer(l);t.SetWidth(round(w*1e6));t.SetStart(pt(aa));t.SetEnd(pt(cc));b.Add(t);t.SetNet(b.FindNet(n));ix.insert(t)
 print(n,l,w,a,c,'nodes',len(pp),flush=True)
# R502/R503's low-current return crosses the only bottom launch corridor for U500.20. Transfer that return through a dedicated six-layer stitch and the PGND farm instead.
for t in list(b.GetTracks()):
 if t.m_Uuid.AsString() in ('826e711e-833f-4692-b0b9-5dc1269ab90e','5fa2931f-4703-43da-af8c-2d056775a1d7') or (t.GetNetname()=='GND' and xy(t.GetEnd())==(153.52,133.09189)):
  if t.GetParentGroup():t.GetParentGroup().RemoveItem(t)
  b.Remove(t)
ix=Index(b); a=P('R503',2);pp=ix.viapos('GND',a,k.B_Cu,d=.54,w=.24,r=3);q=pp[-1];
if a!=q:wire('GND',k.B_Cu,.24,a,q)
v=k.PCB_VIA(b);v.SetPosition(pt(q));v.SetDrill(250000);v.SetWidth(540000);v.SetViaType(k.VIATYPE_THROUGH);b.Add(v);v.SetNet(b.FindNet('GND'));ix.insert(v)
for net,coords in [('+5V',(('U500',20),('C503',1))),('BUCK_VIN',(('C500',1),('C504',1)))]:
 a,c=map(lambda y:P(*y),coords)
 for w in [.7,.5,.35,.25,.20]:
  try:wire(net,k.B_Cu,w,a,c);break
  except ValueError:pass
 else:
  if net=='+5V':
   # Pad-20 breakout crosses the far-side C510 patch: use a clearance-surveyed escape to a nearby output farm and its existing barrel.
   vs=[t for t in b.GetTracks() if t.GetNetname()==net and isinstance(t,k.PCB_VIA)];opt=sorted([xy(t.GetPosition())for t in vs],key=lambda q:math.dist(a,q));ok=False
   for w in [.35,.25,.20]:
    for q in opt[:25]:
     try:wire(net,k.B_Cu,w,a,q);ok=True;break
     except ValueError:pass
    if ok:break
   assert ok,'VOUT still isolated'
  else:
   # Select a through via on either side of the CAM open, not an ideal conductor through U500.
   vv=[xy(t.GetPosition())for t in b.GetTracks() if isinstance(t,k.PCB_VIA) and t.GetNetname()==net];aa=min(vv,key=lambda z:math.dist(z,a));cc=min(vv,key=lambda z:math.dist(z,c)); wire(net,k.In3_Cu,.75,aa,cc)
def zone(n,verts,priority):
 z=k.ZONE(b);z.SetNet(b.FindNet(n));z.SetLayer(k.In3_Cu);z.SetPadConnection(k.ZONE_CONNECTION_FULL);z.SetMinThickness(200000);z.SetLocalClearance(260000);z.SetAssignedPriority(priority);o=z.Outline();o.NewOutline()
 for q in verts:o.Append(pt(q))
 b.Add(z)
zone('/battery/RUN',[(155.6,153),(159.2,153),(164.3,164.5),(164.3,171.2),(152.4,171.2),(152.4,166.2),(155.6,157.4)],203)
zone('GND',[(164.7,151.6),(174.9,151.6),(176.2,153.6),(176.2,158.0),(173.5,166.7),(170.5,171.2),(164.7,171.2)],202)
k.SaveBoard(str(B),b)
