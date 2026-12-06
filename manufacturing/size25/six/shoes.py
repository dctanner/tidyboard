"""Fit real split enclosure-edge support shoes adjacent to horizontal connector mouths.
Inboard jaw clearance is checked separately on both faces; all cable/grip paths are
checked against the entire outer web and both jaws. No virtual holes or moved mouth.
Output native-coordinate boxes (Y-down) for split top lid/base rails, not free-floating washers.
"""
from pathlib import Path
import json,sys,hashlib,math
import pcbnew as k
import numpy as np
from shapely import Polygon,box,STRtree,union_all
B,F=map(Path,sys.argv[1:3]);b=k.LoadBoard(str(B));fit=json.load(open(F));body=[];obs=[];grips=[];vec=lambda p:tuple(v/1e6 for v in p)
def bb(o):
 q=o.GetBoundingBox(False,False) if isinstance(o,k.FOOTPRINT) else o.GetBoundingBox();return box(*[n/1e6 for n in (q.GetLeft(),q.GetTop(),q.GetRight(),q.GetBottom())])
# Conservative registered two-face body/pin/tool shadows. Real BRep recheck separately.
for f in b.GetFootprints():
 obs.append(bb(f).buffer(.22));
 for p in f.Pads():obs.append(bb(p).buffer(.24))
for t in b.GetTracks():
 if isinstance(t,k.PCB_VIA):obs.append(bb(t).buffer(.16))
for t in b.GetDrawings():
 if t.GetLayer() in (k.F_SilkS,k.B_SilkS):obs.append(bb(t).buffer(.1))
for r,row in fit['paths'].items():
 if 'polygon' in row:grips.append(Polygon(row['polygon']).buffer(.20))
ps=k.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(ps,False);ring=ps.COutline(0);board=Polygon([vec(q) for q in ring.CPoints()]);tree=STRtree(obs);path=STRtree(grips);taken=[]; shoes=[];failed=[]
for r,normal in [('J530',(1,0)),('J610',(-1,0)),('J611',(0,-1)),('J201',(0,1)),('HDMI1',(0,1))]:
 mx,my=fit['paths'][r]['mouth'];nx,ny=normal;tx,ty=ny,-nx
 def rect(s,lo,hi,span):
  return Polygon([(mx+s*tx+nx*d+tx*t,my+s*ty+ny*d+ty*t) for d,t in [(lo,-span/2),(hi,-span/2),(hi,span/2),(lo,span/2)]])
 # Search both flanks independently. No support is claimed in a non-existent corner.
 for sign in (-1,1):
  best=None
  for depth in (1.5,1.0,.65):
   for span in (3.,2.4):
    for s0 in np.arange(3.,32.,.15):
     s=float(sign*s0);a=rect(s,-depth,.04,span);allxy=rect(s,-depth,1.25,span);land=rect(s,-depth,-.025,span)
     if not board.covers(land) or tree.query(allxy,predicate='intersects').size or path.query(allxy,predicate='intersects').size:continue
     if any(allxy.distance(g)<.35 for g in taken):continue
     score=abs(s)+4*(1.5-depth)+1.2*(3.-span)
     if best is None or score<best[0]:best=(score,s,span,depth,allxy)
     break
  if best is None:failed.append([r,sign]);continue
  _,s,span,depth,allxy=best;taken.append(allxy);jaw=allxy.bounds;web=rect(s,.04,1.25,span).bounds
  boxes=[[*jaw,-1.08,-.08],[*web,-.08,.8],[*web,.8,1.68],[*jaw,1.68,2.68]]
  shoes.append(dict(port=r,flank=sign,offset_tangent_mm=s,width_mm=span,land_depth_mm=depth,bearing_area_per_face_mm2=depth*span,external_projection_mm=1.25,nominal_upper_lower_clearance_mm=.08,boxes_xyxyzz_mm=boxes))
assert set(s['port'] for s in shoes)>={'J530','J610','J611','J201'},'at least one real shoe needed at each USB & XT mouth';allXY=union_all([board,*taken]).bounds
print(json.dumps(dict(board_sha256=hashlib.sha256(B.read_bytes()).hexdigest(),source='native courtyard/body bounds, all pad+via bounds and planar grip polygons; unverified mechanical load/tolerances',board_bounds_mm=board.bounds,with_support_bounds_mm=allXY,assembly_lip_bbox_mm=[allXY[2]-allXY[0],allXY[3]-allXY[1]],shoes=shoes,unavailable_flanks=failed),indent=2))
