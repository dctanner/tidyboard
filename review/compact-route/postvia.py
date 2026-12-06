"""Find actual two-sided drill-wall clearance and all-layer foreign foil clearance,
then move the single stitch and its endpoints. Native DRC and both drills retest.
"""
import pcbnew as k,shapely as s,math,sys
from pathlib import Path
P=Path(sys.argv[1]).resolve();b=k.LoadBoard(str(P));uid='35eb43ac-4d2d-5f58-b433-e92d7e7e66bd';t=next(t for t in b.GetTracks() if t.m_Uuid.AsString()==uid);p=t.GetPosition();xy=lambda v:tuple(n/1e6 for n in v);L=list(b.GetEnabledLayers().CuStack());orig=s.Point(xy(p));obs=[]
for o in [*b.GetTracks(),*b.GetPads()]:
 q=o.GetBoundingBox();rect=s.box(q.GetLeft()/1e6,q.GetTop()/1e6,q.GetRight()/1e6,q.GetBottom()/1e6)
 if orig.distance(rect)>1.4:continue
 if o.GetNetname()=='+5V':
  if isinstance(o,k.PCB_VIA) and o!=t:obs.append(s.Point(xy(o.GetPosition())).buffer(.15+o.GetDrillValue()/2e6+.255));
  continue
 for l in L:
  if not o.IsOnLayer(l):continue
  pp=k.SHAPE_POLY_SET();o.TransformShapeToPolygon(pp,l,0,2000,k.ERROR_OUTSIDE);
  for i in range(pp.OutlineCount()):
   c=pp.COutline(i);g=s.Polygon([xy(c.CPoint(j))for j in range(c.PointCount())]).buffer(0);obs.append(g.buffer(.3+.211))
  break
 if isinstance(o,k.PAD) and o.GetAttribute()==k.PAD_ATTRIB_NPTH:obs.append(s.Point(xy(o.GetPosition())).buffer(max(o.GetDrillSize())/2e6+.15+.457))
g=s.union_all(obs);x,y=xy(p);opts=[]
for i in range(-60,61):
 for j in range(-60,61):
  a,c=x+i*.01,y+j*.01
  if not g.covers(s.Point(a,c)):opts.append((i*i+j*j,a,c))
assert opts;_,a,c=min(opts);dest=k.VECTOR2I(round(a*1e6),round(c*1e6));print('new stitch',p,dest)
for t in b.GetTracks():
 if t.GetNetname()!='+5V':continue
 if t.GetStart()==p and t.GetEnd()==p:t.Move(dest-p)
 else:
  if t.GetStart()==p:t.SetStart(dest)
  if t.GetEnd()==p:t.SetEnd(dest)
k.SaveBoard(str(P),b)
