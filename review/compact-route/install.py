"""Fitted / service / drill-tool metrics bound to the actual target STEP bodies
and registered native pin and grip geometry. Static nominal envelopes; no claim
about real insertion-force load, bending, fastener preload, or thermal operation.
"""
import csv,json,hashlib,sys,math
from pathlib import Path
import pcbnew as k,shapely as s
B,W,C=map(Path,sys.argv[1:]);h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();b=k.LoadBoard(str(B.resolve()));boxes=json.load(open(W/'solid-fit.json'));poses={r['ref']:r for r in csv.DictReader((W/'native-occurrences.csv').open())};fit=json.load(open(C/'fit.json'));reg=json.load(open(C/'register.json'));proof=json.load(open(W/'native-proof.json'));assert boxes['occurrences']==len(poses)==247 and boxes['board_sha256']==proof['board_sha256']==h(B)==reg['board_sha256'] and h(W/'native-all.step')==boxes['native_assembly_sha256'];bb=boxes['occurrence_boxes_xyz_y_up_mm'];bounds=reg['outline']['bounds_mm'];x,y,X,Y=bounds;x=min(x,*[a[0]for a,b in bb.values()]);X=max(X,*[b[0]for a,b in bb.values()]);y=min(y,*[-b[1]for a,b in bb.values()]);Y=max(Y,*[-a[1]for a,b in bb.values()]);z=min(0,*[a[2]for a,b in bb.values()]);Z=max(1.6,*[b[2]for a,b in bb.values()]);G=[pt for v in fit['paths'].values() for pt in v.get('polygon',[])];xg=min(x,*[p[0] for p in G]);yg=min(y,*[p[1]for p in G]);Xg=max(X,*[p[0]for p in G]);Yg=max(Y,*[p[1]for p in G]);strokes={r:t['straight_stroke_mm'] for r,t in fit['vertical_harness_review'].items()}|{'J105':fit['paths']['J105']['approach_mm']};v=[float(poses[r]['render_surface_z_mm'])+(-1 if poses[r]['side']=='bottom' else 1)*(d+float(poses[r]['height_above_seat_mm'])) for r,d in strokes.items()];post={}
for r in ['H1','H2','H3','H4']:
 f=b.FindFootprintByReference(r);px,py=[u/1e6 for u in f.GetPosition()];point=s.Point(px,-py);opts=[]
 for n,(lo,hi) in bb.items():
  if hi[2]<-2.5 or lo[2]>4.1:continue
  opts.append((point.distance(s.box(lo[0],lo[1],hi[0],hi[1]))-3.2,n))
 d,n=min(opts);post[r]={'primary_centre':[px,py],'nearest_AABB_ref':n,'3p2_radius_tool_to_body_AABB_mm':d}
print(json.dumps(dict(board_sha256=h(B),official_module_plus_refs=len(poses),nonmating_interferences=[v for v in boxes['positive_common_volumes'] if not v['mating_interfaces']],boolean_failures=boxes['boolean_failures'],xyz_nominal_mm=[X-x,Y-y,Z-z],installed_bbox_area_mm2=(X-x)*(Y-y),simultaneous_service_xyz_mm=[Xg-xg,Yg-yg,max([Z,*v])-min([z,*v])],service_bbox_mm2=(Xg-xg)*(Yg-yg),proxy_post_tool=post,vertical_approach_neighbors=fit['vertical_harness_review'],plug_conflicts=fit['objections'],note='R3.2 cylindrical tool vs fitted XY AABBs where Z ranges overlap a 2.5-mm fastener on either face. Finite load capacity/retention and actual cable/fastener signoff not proven.'),indent=2))
