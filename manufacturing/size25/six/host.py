"""Full six-sheet source+return solve. Refuse mismatched board hash or any missing layer.
Uses pinned upstream finish95 FEM including consistent mesh snap and residual checks.
No power/thermal or hardware verification is implied by this finite-element model.
"""
import os,sys,itertools,json,gzip,hashlib
from pathlib import Path
sys.path.insert(0,os.environ['TB_EXACT']+'/hardware/tidyboard/tools');import host_fem as m
from shapely import box
c,bb,dest,area=map(str,sys.argv[1:5]);d=json.load(gzip.open(c));j=json.load(open(bb));assert d['sha256']==j['board_sha256']; assert len(d['thickness'])==6 and j['layers']==6;bound=j['bounds_mm'];roi=box(*[x+(1 if i>=2 else -1)*.5 for i,x in enumerate(bound)]);K,p=m.assemble(d,float(area),roi=roi,vertex_snap_mm=.0001)
res=dict(board_sha256=d['sha256'],bounds_mm=bound,roi_mm=roi.bounds,max_triangle_area_mm2=float(area),snap_mm=.0001,rows=[])
for dist,temp in [(True,80),(False,80),(True,20),(True,-40)]:
 src,contact,factor={80:(4.96,50,.9),20:(5.06827,40,1),-40:(5.19,50,.9)}[temp]
 for o in itertools.product((0,1),repeat=2):
  row=m.solve(K,p,d,temp,o,src,contact,factor,dist);row['load_case']='distributed 8.50 A' if dist else '5A CM5 stress not rating';res['rows'].append(row);print(dist,temp,o,row['J530_V'],row['J611_V'],row['CM5_V'],flush=True);Path(dest).write_text(json.dumps(res,indent=1)+'\n')
