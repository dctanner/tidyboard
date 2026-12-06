"""Frozen old holder only: union XY projections of tessellated STEP faces at two tolerances.
In-plane rotation and back-face reflection preserve area. No vendor geometry redistributed.
"""
from pathlib import Path
import hashlib,json,sys
from build123d import import_step
from shapely import Polygon,union_all
p=Path(sys.argv[1]);digest=hashlib.sha256(p.read_bytes()).hexdigest();assert digest=='66c17becb36ef719e1405e13451a402856396164745f07c43c94a6823390a019';s=import_step(str(p));bb=s.bounding_box();rows=[]
for tol in (.02,.005):
 polys=[]
 for face in s.faces():
  vs,tris=face.tessellate(tol,.12);xy=[(v.X,v.Y) for v in vs]
  for a,b,c in tris:
   tri=Polygon([xy[a],xy[b],xy[c]])
   if tri.area>1e-12:polys.append(tri)
 proj=union_all(polys);rows.append(dict(tolerance_mm=tol,triangles=len(polys),projected_mm2=proj.area))
print(json.dumps(dict(source_board_sha256='bdc0f75fa925b3d7b47888159d302c8653aaaf6d8ecff21a1de598cf059ae4af',removed='F201',source_step_sha256=digest,nominal_box_mm2=bb.size.X*bb.size.Y,results=rows,notes='Estimates from the nominal retired part. Body material shadow, courtyard, metal, access clearance and savings in actual outline are different quantities.'),indent=2))
