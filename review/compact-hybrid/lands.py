"""Independent plotted-land pose check of the two asymmetric modules. RDG uses TI RDG0025A land-pattern coordinates, VCD the recorded drawing boundary vectors (4230162/A); no native pad geometry used to construct expected shapes. Not a solder or reel signoff."""
import sys,hashlib,json
from pathlib import Path
import shapely as s
from shapely.affinity import affine_transform
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'manufacturing/argo-process'));from plot_check import read_x2,geom
W=Path(sys.argv[1]);c=W/'strap-cam';models=json.loads((W/'strap-fit/assembly.json').read_bytes());pins={};
for ext in ('gtl','gbl'):
 for o,a in read_x2(next((c/'films').glob('*.'+ext))):
  v=a.get('.P')
  if v and v[0] in ('U500','U508') and v[1]:pins.setdefault((ext,v[0],v[1]),[]).append(geom(o))
rect=lambda x,y,w,h:s.box(x-w/2,y-h/2,x+w/2,y+h/2);d={}
for i in range(1,21):
 j=min(i,21-i);d[str(i)]=rect((-1 if i<=10 else 1)*(2.75 if j in (1,10)else 3.025),-3.075 if j==1 else 3.075 if j==10 else -2.275+.65*(j-2),1.4 if j in (1,10)else .85,.5 if j in (1,10)else .35)
for i,x,y,w,h in [(21,-.6,-1.92,1.2,2.52),(22,.6,-1.92,1.2,2.52),(23,0,0,1.8,.51),(24,-.6,1.92,1.2,2.52),(25,.6,1.92,1.2,2.52)]:d[str(i)]=rect(x,y,w,h)
vc={p:s.Polygon(pts) for p,pts in json.loads((R/'review/compact-power/VCD0009A-lands.json').read_bytes()).items()};res={}
for ref,shapes in [('U500',d),('U508',vc)]:
 m=models['models'][ref];bottom=m['side']=='bottom';l='gbl' if bottom else 'gtl';assert m['angle_deg']==0 and bottom==(ref=='U500');errors={}
 for n,p in shapes.items():
  q=s.union_all(pins.pop((l,ref,n)));expected=affine_transform(p,[1,0,0,1 if bottom else -1,m['x_mm'],-m['y_mm']]);err=q.hausdorff_distance(expected);assert err<.001,(ref,n,err);errors[n]=round(err,7)
 res[ref]=dict(side=m['side'],copper_layer=l,land_count=len(shapes),numbered_land_max_Hausdorff_mm=max(errors.values()),pin_1_drawing_centroid_xy_mm=list(shapes['1'].centroid.coords)[0],ref_origin_native_xy_mm=[m['x_mm'],m['y_mm']]);
assert not pins;print(json.dumps(dict(native_sha256=models['board_sha256'],land_patterns=res,scope='Named Gerber lands against signed assembly-view artwork; verify physical feeder mark, package drawing revision, orientation and vendor stencil before qualification.'),indent=2))
