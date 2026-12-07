"""Apply the four surface-hybrid leakage layout corrections to c9238ab natively.
Run in KiCad 10 environment on a private copy. UUIDs deterministic. No change to stack, schematic or protections.
"""
import hashlib,sys,uuid,math,gc
gc.disable()
from pathlib import Path
import pcbnew as k
from shapely.geometry import box,LineString
B=Path(sys.argv[1]);assert hashlib.sha256(B.read_bytes()).hexdigest()=='03f69d6187d06cda9abeff551627899f72d70b100fbc32ed4f797fd07813f0fe';b=k.LoadBoard(str(B));F=k.F_Cu;R=k.B_Cu;I=k.In2_Cu;fps={f.GetReference():f for f in b.GetFootprints()};xy=lambda v:tuple(i/1e6 for i in v);V=lambda p:k.VECTOR2I(*[round(e*1e6)for e in p]);idx=0
def uid(t):
 global idx;idx+=1;t.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'tidyboard/can-leakage/v1/'+str(idx)))))
def track(n,l,w,*points):
 for a,c in zip(points,points[1:]):
  if a==c:continue
  t=k.PCB_TRACK(b);uid(t);t.SetStart(V(a));t.SetEnd(V(c));t.SetWidth(round(w*1e6));t.SetLayer(l);t.SetNet(b.FindNet(n));b.Add(t)
  if n.startswith('USB30_D_'):next(g for g in b.Groups()if g.GetName()=='Carrier95 host companion pair').AddItem(t)
def via(n,x,y):
 t=k.PCB_VIA(b);uid(t);t.SetPosition(V((x,y)));t.SetWidth(600000);t.SetDrill(300000);t.SetNet(b.FindNet(n));b.Add(t)
def rem(t):
 if t.GetParentGroup():t.GetParentGroup().RemoveItem(t)
 b.Remove(t)
# Move actual native footprints. Shift the opposing ZK pair .55 mm north, away from the corner of the adjoining C525 land.
pos={'C510':(152.83,132.0),'C560':(179.95,106.71),'C526':(152.87461,103.7719),'C561':(152.87461,103.7719)};fps['C560'].SetOrientationDegrees(0)
for r,p in pos.items():fps[r].SetPosition(V(p))
# Protect 6.8 max square body/base plus .10 lateral seated position allowance on each edge.
# Only the two footprint lands are allowed in this surface projection. Toe connections outside.
for r in ('C510','C560','C526','C561'):
 f=fps[r];x,y=xy(f.GetPosition());z=k.ZONE(b);uid(z);z.SetZoneName(r+' Panasonic leakage exclusion: mounted face');z.SetIsRuleArea(True);z.SetDoNotAllowTracks(True);z.SetDoNotAllowVias(True);z.SetDoNotAllowPads(False);z.SetDoNotAllowFootprints(False);z.SetDoNotAllowZoneFills(True);z.SetLayer(f.GetLayer());p=z.Outline();p.NewOutline()
 for dx,dy in [(-3.5,-3.5),(3.5,-3.5),(3.5,3.5),(-3.5,3.5)]:p.Append(V((x+dx,y+dy)))
 b.Add(z);z.thisown=False
P='+PACK_RUN';G='GND';S='S_PRE';out=pos['C526'];x,y=out
original_tracks=list(b.GetTracks());original_tracks.sort(key=lambda t:t.m_Uuid.AsString())
for t in original_tracks:
 n=t.GetNetname();a,c=xy(t.GetStart()),xy(t.GetEnd());l=t.GetLayer();v=isinstance(t,k.PCB_VIA)
 if v:
  if n==G and a in ((178.437,104.185),(178.437,103.465)):t.SetPosition(V((177.97 if a[1]>104 else 178.90,102.64)))
  if n==G and a in ((155.995,129.20661),(155.995,130.40661)):t.SetPosition(V((156.8,128.70) if a[1]<130 else (157.86,129.75)))
  if (n in (G,S) and a[1]==106.0 and a[0] in (149.65461,150.69461,155.05461,156.09461)):rem(t)
  continue
 if (n==G and (a in ((155.995,129.20661),(155.995,130.40661)) or a in ((155.995,129.86711),(155.995,129.74611)))) or (n==P and l==R and (a==(162.3,117.56) or c==(162.3,117.56))) or (n in (G,S) and c[1]==106.0 and c[0] in (149.65461,150.69461,155.05461,156.09461)) or (n==G and l==F and a in ((152.39945,110.41462),(152.39945,106.7),(151.3541,105.6))) or(n==S and l==F and a in ((156.69963,107.0572),(156.69963,105.8247))):rem(t);continue
 if l==F and n==G and LineString([a,c]).buffer(t.GetWidth()/2e6).intersects(box(149.33,128.5,156.33,135.5)):rem(t);continue
 if l==F and n in ('USB30_D_N','USB30_D_P') and a[0]==147.296138 and c[0]==157.96298:
  # Parallel shallow four-segment displacement. Net length increments equal; adjacent In1 return unchanged.
  rem(t);d=.1625 if n.endswith('P') else -.1625;track(n,l,.16,a,(147.55-d/3,a[1]),(148.75-d/3,a[1]+.9),(156.50+d/3,a[1]+.9),(157.7+d/3,a[1]),c);continue
 if n=='VBUS_EN' and l==R and a in [(149.85736,109.7),(152.934,107.5875),(154.47233,106.53125),(155.0,107.0),(157.65,107.0)]:rem(t);continue
 if l==F and n=='SERVO_12V_SW':
  if 149.17<=a[0]<=158.18 and 135.7<a[1]<137.11:rem(t)
# Removed GND branches are reconnected to adjacent GND planes through dedicated external returns.
track(G,F,.35,(152.39945,110.41462),(151.8,109.8));via(G,151.8,109.8)
# True polyline offset preserves host companion width/gap/return; adjacent non-data drive branch is reconnected below, unchanged width.
# Paired output terminals stay at original XY. External common F/B transfer vias, no via inside seal or terminal land.
for n,xx,sg in [(G,x-4.15,-1),(S,x+4.15,1)]:
 for dy in [-.48,.48]:
  vx=xx+sg*.92;vy=y+dy;via(n,vx,vy)
  for l in (F,R):track(n,l,.52,(xx,vy),(vx,vy))
track(S,F,.55,(156.69963,107.0572),(157.67,106.4),(157.94461,104.2519));track('VBUS_EN',R,.20,(149.85736,109.7),(151.95,108.27),(157.60,108.27),(159.0873,106.78),(159.0873,105.5627))
for a,c in [((156.8,128.70),(157.195,129.20661)),((157.86,129.75),(157.195,130.20661))]:track(G,k.In3_Cu,.62,a,c)
# Fixed native coordinates from the bounded clearance search; no private solver dependency.
via(G,148.3688,127.6613);track(G,F,.26,(150.26884,127.46132),(148.3688,127.6613));track(G,F,1.25,(149.61694,127.5373),(148.375,125.4573),(145.815,125.4573),(145.495,126.2573),(145.495,129.4573),(146.455,130.2573),(147.095,130.43689));track(G,F,.62,(148.7,132),(147.415,130.59689),(147.095,130.43689));track(P,F,.78,(158.31011,132.86701),(157.1,132));
via(P,174.97,107.25);track(P,R,.72,(175.78,106.71),(174.97,107.25));track(P,I,.75,(174.97,107.25),(172.06,106.93),(166.14,110.29),(162.78,117.33),(162.3,117.56));via(G,185.65,107.25);track(G,R,.72,(184.12,106.71),(185.65,107.25));
# Same switched-output net: 1.2 mm on 0.5 oz inner instead of 0.6 mm on 1 oz outer; paired external barrels at both ends. Not a new current rating.
serv='SERVO_12V_SW';a=(149.176293,137.097);p=(148.3763,136.797);c=(159.38231,137.90334);q=(159.7823,139.1033);u=(160.6823,139.1033)
for v in [a,p,q,u]:via(serv,*v)
track(serv,I,1.20,a,(155.7363,139.337),(159.0963,138.377),(159.5763,138.697),q);track(serv,I,.65,a,p);track(serv,I,.65,q,u);track(serv,F,.60,a,p);track(serv,F,.60,c,q);track(serv,F,.60,c,u)
# Save explicit copper first; the separately reread native verifies serializable rule areas before refill.
k.SaveBoard(str(B),b);refilled=k.LoadBoard(str(B));zones=refilled.Zones();assert len(zones)==66;filler=k.ZONE_FILLER(refilled);filler.Fill(zones);k.SaveBoard(str(B),refilled)
