"""Independent X2 flash/region check against the VCD0009A drawing polygons."""
import hashlib, json, sys
from pathlib import Path
import shapely as s
from shapely.affinity import affine_transform
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'manufacturing/argo-process'))
from plot_check import read_x2,geom
W=Path(sys.argv[1]);A=json.loads((W/'fit1/assembly.json').read_bytes());p=A['items']['U508'];pins={}
orientation=json.loads((W/'fit1/orientation.json').read_bytes());assert orientation['board']==A['board_sha256'] and orientation['registered']['U508']['side']=='top' and p['rot']==0
for o,a in read_x2(next((W/'cam1/films').glob('*.gtl'))):
    pin=a.get('.P')
    if pin and pin[0]=='U508' and pin[1]:pins.setdefault(pin[1],[]).append(geom(o))
points=json.loads((R/'review/compact-power/VCD0009A-lands.json').read_bytes());assert len(points)==9 and pins.keys()==points.keys();x,y=p['xy'];errors={}
for pin,poly in points.items():
    nominal=affine_transform(s.Polygon(poly),[1,0,0,-1,x,-y]);errors[pin]=s.union_all(pins[pin]).hausdorff_distance(nominal)
assert max(errors.values())<.001
print(json.dumps({'board':A['board_sha256'],'ref':'U508','native_origin_F_mm':[x,y],'angle_deg':0,'per_numbered_land_Hausdorff_mm':errors,'basis':'signed top copper against 4230162/A VCD land drawing, not physical reel verification'},indent=2))
