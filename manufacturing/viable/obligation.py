"""Return occupied copper, cooling, mating hardware and tools in the closed board.
Same conservative local masks as the audited d3e7d75 carve. No soldered part is
assumed movable and unpopulated cells are never treated as heat-sink evidence.
"""
import sys,json
from pathlib import Path
import pcbnew as k
from shapely import box,Polygon,Point,union_all,to_wkb,from_wkb,LineString
M=lambda v:tuple(i/1e6 for i in v)
def region(o):
 def ring(q):return [M(v) for v in q.CPoints()]
 return union_all([Polygon(ring(o.Outline(i)),[ring(o.Hole(i,j)) for j in range(o.HoleCount(i))]) for i in range(o.OutlineCount())])
def masks(b,east_mouth=None):
 p=k.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(p,False);base=region(p);needed=[];bounds=lambda q:box(q.GetLeft()/1e6,q.GetTop()/1e6,q.GetRight()/1e6,q.GetBottom()/1e6)
 def take(s,z):
  if not s.is_empty:needed.append(s.buffer(z,quad_segs=8))
 for t in b.GetTracks():
  l=t.GetLayer();o=k.SHAPE_POLY_SET();t.TransformShapeToPolygon(o,l,0,20000,k.ERROR_OUTSIDE);n=t.GetNetname();take(region(o),2.5 if n.startswith(('USB','HDMI','CTX','CRX','PCIE','OTG_D')) else .8)
 for f in b.GetFootprints():
  r=f.GetReference();s=bounds(f.GetBoundingBox(False,False))
  if r=='J201' and east_mouth is not None:
   # Existing XT60 drawing has 0.525 mm body overhang at its native lip.
   # This exception clips only the body support, never copper, bore, silk or thermal masks.
   assert f.IsFlipped() and f.GetOrientationDegrees()==90 and abs(s.bounds[2]-east_mouth-.525)<.001
   needed.append(s.buffer(.36).intersection(box(-1e3,-1e3,east_mouth,1e3)))
  else:take(s,.36)
  for p in f.Pads():take(bounds(p.GetBoundingBox()),.77)
  for t in [*f.GraphicalItems(),*f.GetFields()]:
   if t.GetLayer() in (k.F_SilkS,k.B_SilkS) and (not hasattr(t,'IsVisible') or t.IsVisible()):take(bounds(t.GetBoundingBox()),.37)
  if r in 'U500 U510 Q201 Q202 Q301 U101 U201 Q101 Q102 K301 L101 L510 Q900 U905'.split():take(s,8.)
  if r in ('H1','H2','H3','H4'):take(Point(M(f.GetPosition())),4.)
 for z in b.Zones():
  if z.GetIsRuleArea() or z.GetNetname()!='GND':take(region(z.Outline()),.60)
 for t in b.GetDrawings():
  if t.GetLayer() in (k.F_SilkS,k.B_SilkS):take(bounds(t.GetBoundingBox()),.4)
 return base,union_all(needed).intersection(base)
if __name__=='__main__':
 b=k.LoadBoard(sys.argv[1]);base,need=masks(b);Path(sys.argv[2]).write_bytes(to_wkb(need));print(base.bounds,need.area,need.convex_hull.area);y=base.bounds[1]
 while y<base.bounds[3]:
  z=need.intersection(box(100,y,250,y+3));print(round(y,1),tuple(round(i,1) for i in z.bounds));y+=3
