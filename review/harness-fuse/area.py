"""Measure only the retired bottom courtyard; not a global placement or shrink proof."""
import hashlib,sys,json,math
from pathlib import Path
import pcbnew as k
from shapely import box,Polygon,Point,union_all
before,after=map(Path,sys.argv[1:3]);sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(before)=='bdc0f75fa925b3d7b47888159d302c8653aaaf6d8ecff21a1de598cf059ae4af';a,b=map(lambda p:k.LoadBoard(str(p)),(before,after));f=a.FindFootprintByReference('F201')
def geom(ps):
 def pts(ring):return [tuple(j/1e6 for j in ring.CPoint(i)) for i in range(ring.PointCount())]
 return union_all([Polygon(pts(ps.Outline(i)),[pts(ps.Hole(i,j)) for j in range(ps.HoleCount(i))]) for i in range(ps.OutlineCount())])
c=geom(f.GetCourtyard(k.B_CrtYd));cp=[];metal=[];count=0
for g in b.GetFootprints():
 poly=geom(g.GetCourtyard(k.B_CrtYd));cp.append(c.intersection(poly))
 for p in g.Pads():
  if p.IsOnLayer(k.B_Cu):metal.append(c.intersection(geom(p.GetEffectivePolygon(k.B_Cu))))
for t in b.GetTracks():
 if t.IsOnLayer(k.B_Cu):
  ps=k.SHAPE_POLY_SET();t.TransformShapeToPolygon(ps,k.B_Cu,0,1000,k.ERROR_OUTSIDE);g=c.intersection(geom(ps));metal.append(g)
  if t.GetClass()=='PCB_VIA' and c.covers(Point(*[v/1e6 for v in t.GetPosition()])):count+=1
pad=union_all([geom(p.GetEffectivePolygon(k.B_Cu)) for p in f.Pads()]);holes=sum(math.pi*(p.GetDrillSize().x/2e6)**2 for p in f.Pads());print(json.dumps(dict(board_sha256=sha(after),baseline_sha256=sha(before),retired_courtyard_bounds_mm=c.bounds,courtyard_mm2=c.area,bounding_rectangle_mm2=box(*c.bounds).area,old_four_pad_discs_gross_mm2=pad.area,old_four_finished_holes_mm2=holes,old_four_annuli_one_face_mm2=pad.area-holes,remaining_neighbor_bottom_courtyards_in_window_mm2=union_all(cp).area,remaining_bottom_tracks_vias_pads_gross_in_window_mm2=union_all(metal).area,new_via_centres_in_window=count,window_outside_other_courtyards_and_explicit_bottom_metal_mm2=c.difference(union_all(cp+metal)).area,notes='Unbuffered projected inventory within prior B.CrtYd, not a guaranteed placeable rectangle. Cu includes gross flash silhouettes; does not remove GND fill or reserve clearances, test access, top-side shafts and inner routing.'),indent=2))
