"""Diagnostic only: transfer individually registered scalar bounding boxes from the frozen exact95 fitted BReps, not artwork/placement/render evidence. Exact quarter turns/no changes in side/part required. Report actual projected extents, possible XYZ interferences, axial approaches and support. Not a substitute for a fresh passing model/CAM gate."""
import sys,csv,json,itertools,hashlib,math
from pathlib import Path
from cells import S,SHA,ROOT,xy,k
from shapely import Point,box,Polygon,union_all,MultiPoint
from shapely.affinity import rotate,translate
sys.path.insert(0,str(ROOT/'hardware/tidyboard/tools'));from fit_paths import screen
from fabstack import native,files

def inspect(B,W,bodies):
 reg=json.loads((W/'register.json').read_text());assert reg['board_sha256']==hashlib.sha256(B.read_bytes()).hexdigest() and native(B)['name']=='JLC08161H-3313' and len(files(W/'films',8))==8; j=json.loads(bodies.read_text());assert j['board_sha256']==SHA and j['occurrences']==248 and j['native_assembly_sha256']==json.loads((ROOT/'review/exact95/models/interference.json').read_text())['native_assembly_sha256'];old=k.LoadBoard(str(S));b=k.LoadBoard(str(B));Z={};P={};sides={};
 for r,(a,c) in j['occurrence_boxes_xyz_y_up_mm'].items():
  f,g=old.FindFootprintByReference(r),b.FindFootprintByReference(r);t=f.GetOrientationDegrees()-g.GetOrientationDegrees();assert abs(t/90-round(t/90))<1e-7 and f.GetLayer()==g.GetLayer() and f.GetFPIDAsString()==g.GetFPIDAsString();u,v=xy(f.GetPosition());x,y=xy(g.GetPosition());G=box(a[0],-c[1],c[0],-a[1]);P[r]=translate(rotate(G,t,origin=(u,v)),x-u,y-v);Z[r]=(a[2],c[2]);sides[r]=g.GetLayer()
 fs={f.GetReference():f for f in b.GetFootprints()};posts=[xy(fs[r].GetPosition()) for r in ['H1','H2','H3','H4']];hull=MultiPoint(posts).convex_hull;support={r:Point(xy(fs[r].GetPosition())).distance(hull) for r in ['J201','J401','J530','J610','J611','HDMI1','J800']};topo=k.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(topo,False) and topo.OutlineCount()==1;cc=topo.COutline(0);pcb=Polygon([xy(cc.CPoint(i)) for i in range(cc.PointCount())]);fit=screen(b,None);ex=union_all([pcb,*P.values()]);x,y,X,Y=ex.bounds;zc=min(z for z,Z in Z.values());Zc=max(Z for z,Z in Z.values());coll=[]
 for r,s in itertools.combinations(sorted(P),2):
  z=min(Z[r][1],Z[s][1])-max(Z[r][0],Z[s][0]);zxy=P[r].intersection(P[s]).area
  if z>1e-5 and zxy>1e-5:coll.append([r,s,zxy,z]);
 grip=[Polygon(a['polygon']) for a in fit['paths'].values() if 'polygon' in a];xx,yy,xx2,yy2=union_all([ex,*grip]).bounds;v={};zlo,zhi=zc,Zc
 for r,d in [('J202',30),('J203',30),('J401',30),('J800',30),('J105',20)]:
  area=P[r].buffer(1,join_style='mitre');back=sides[r]==k.B_Cu;end=Z[r][0]-d if back else Z[r][1]+d;zlo=min(zlo,end);zhi=max(zhi,end);v[r]=dict(direction='-Z' if back else '+Z',tip_mm=end,bodies_in_1mm_expanded_grip_projection=[s for s in P if s!=r and sides[s]==sides[r] and area.intersection(P[s]).area>.001],bodies_crossed_above_tip=[s for s in P if s!=r and sides[s]==sides[r] and area.intersection(P[s]).area>.001 and (Z[s][0]<Z[r][0] if back else Z[s][1]>Z[r][1])]);
 return dict(board_sha256=reg['board_sha256'],exact95_scalar_bbox_source_sha256=hashlib.sha256(bodies.read_bytes()).hexdigest(),source_STEP_sha256=j['native_assembly_sha256'],fitted_refs=len(P),baseline_XYZ=[95,100.647,40.4314],installed_XYZ=[X-x,Y-y,Zc-zc],installed_XY_bbox_area=(X-x)*(Y-y),overhang_per_ref_mm2={r:p.difference(pcb).area for r,p in P.items() if p.difference(pcb).area>1e-6},possible_AABB_intersections_XY_area_Z_depth=coll,additional_interference_checks_required=True,service_XYZ=[xx2-xx,yy2-yy,zhi-zlo],axial_grips=fit['paths'],two_dimensional_grip_objections=fit['objections'],vertical_grips=v,support_posts_mm=posts,support_hull_mm2=hull.area,socket_axis_outside_hull_mm=support,limits='Conservative scalar screens only. Rigid quarter turns preserve individual AABB extents; overlapping AABBs are not proof of contacting solids. XY axial grip & Z tip numbers exclude enclosure, boot bends and fastener/assembly tolerances. No new qualified 3D render without positive complete 8-layer gate.')
if __name__=='__main__':print(json.dumps(inspect(*map(Path,sys.argv[1:4])),indent=1))
