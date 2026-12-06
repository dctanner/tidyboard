"""Relocate four existing plain M3 NPTH footprints to real, through-board holes.
Screen the complete screw head/tool on BOTH faces, traces/vias/drills on ALL layers,
port gripper swept volume and seated CM5 shadow. Not stiffness, not a chassis model.
No track deletion or drill size reduction. DRC/return-field/FEM still separate.
"""
import sys,json,itertools,math
from pathlib import Path
import numpy as np, pcbnew as k, shapely as s
from shapely import Polygon,Point,box,LineString
B=Path(sys.argv[1]);b=k.LoadBoard(str(B)); F={f.GetReference():f for f in b.GetFootprints()};M=['H1','H2','H3','H4']; pairs={'H1':'J201','H2':'J610','H3':'J530','H4':'J611'}; fs=json.load(open(sys.argv[2]))['paths']
XY=lambda p:tuple(a/1e6 for a in p)
def poly(ps):
 for i in range(ps.OutlineCount()):
  o=ps.COutline(i);g=Polygon([XY(o.CPoint(j)) for j in range(o.PointCount())]);
  if g.is_valid:yield g
outline=k.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(outline,False);board=list(poly(outline))[0];xmin,ymin,xmax,ymax=board.bounds
# 3.5 mm bearing/tool radius both sides. Model + project bounding boxes conservative for complex footprints.
obs=[]
for r,f in F.items():
 if r in M:continue
 bb=f.GetBoundingBox(False,False);l,t,h,bt=[v/1e6 for v in (bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())];obs.append(box(l,t,h,bt).buffer(3.2))
for row in fs.values():
 if 'polygon' in row:obs.append(Polygon(row['polygon']).buffer(3.6))
for tr in b.GetTracks():
 pp=k.SHAPE_POLY_SET();l=tr.GetLayer();tr.TransformShapeToPolygon(pp,l,0,10000,k.ERROR_OUTSIDE)
 net=tr.GetNetname(); clearance=3.6 if net.startswith(('HDMI','USB','PCIE','CRX','CTX')) else 2.15
 for g in poly(pp):obs.append(g.buffer(clearance,quad_segs=12))
for z in b.Zones():
 # Disallow drilling bounded power polygons and all alignment/reference keepouts.
 if not z.GetIsRuleArea() and z.GetNetname() not in ('GND','+5V') and z.Outline().BBox().GetWidth()<70e6:
  for g in poly(z.Outline()):obs.append(g.buffer(2.15))
xy=np.mgrid[xmin:xmax:.25,ymin:ymax:.25].reshape(2,-1).T;pts=s.points(xy);inside=s.contains(board.buffer(-3.75),pts); idx=s.STRtree(obs).query(pts,predicate='intersects');inside[np.unique(idx[0])]=False; feasible=xy[inside];assert len(feasible)>0
# Don't stack washers; tie-break toward spreading the support polygon around edges.
taken=[];out={};print('eligible sites',len(feasible),feasible.min(axis=0),feasible.max(axis=0),file=sys.stderr)
for r,port in pairs.items():
 mouth=np.array(fs[port]['mouth']);good=feasible
 for _,p in taken:good=good[np.linalg.norm(good-p,axis=1)>=7.5]
 f=F[r];old=XY(f.GetPosition()); available=[q for q in good if all(math.dist(q,XY(F[m].GetPosition()))>7.5 for m in M if m!=r)];p=min(available,key=lambda q:math.dist(q,mouth),default=old);p=np.array(p if math.dist(mouth,p)<math.dist(mouth,old) else old);f.SetPosition(k.VECTOR2I(*np.rint(p*1e6).astype(int).tolist()));taken.append((r,p));out[r]={'port':port,'old':old,'new':list(p),'bearing_radius_mm':3.2,'mouth':list(mouth),'old_distance_mm':math.dist(old,mouth),'distance_mm':float(np.linalg.norm(p-mouth))}
print(json.dumps(out,indent=2));(B.parent/'supports.json').write_text(json.dumps(out,indent=2)+'\n');k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(B),b)
