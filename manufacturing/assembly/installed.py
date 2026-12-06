"""Measured assembly exterior from the actual exported fitted STEP (including installed CM5).
Union the known carrier outline bbox; report supported horizontal grip strokes separately.
No unspecified cable bend, enclosure/cooler/fastener or fan is invented. Native STEP uses
cartesian Y up; report lengths/registered coordinates in KiCad's Y-down board frame.
Use isolated build123d Python. The tested fit.json must be from this same candidate."""
import sys,json,hashlib,csv
from pathlib import Path
from build123d import import_step
sys.path.append(str(Path(__file__).resolve().parents[2]/'review/render-assets'));from revision import count

def access(d,proof,fit):
 j=json.loads(fit.read_text());rows={r['ref']:r for r in csv.DictReader((proof.parent/'native-occurrences.csv').open())};strokes={r:v['straight_stroke_mm'] for r,v in j['vertical_harness_review'].items()};strokes['J105']=j['paths']['J105']['approach_mm'];endplanes={}
 for ref,depth in strokes.items():
  r=rows[ref];back=r['side']=='bottom';endplanes[ref]=float(r['render_surface_z_mm'])+(-1 if back else 1)*(float(r['height_above_seat_mm'])+depth)
 Z=max(d['cad_mm_max'][2],max(endplanes.values()));z=min(d['cad_mm_min'][2],min(endplanes.values()));d['vertical_stroke_from_nominal_body_tip_end_z_mm']={r:round(x,3) for r,x in endplanes.items()};d['conservative_simultaneous_service_xyz_mm']=[*d['installed_plus_planar_grips_xy_mm'],round(Z-z,3)];return d

def run(step,proof,fit,bounds):
 native=json.loads(proof.read_text());j=json.loads(fit.read_text());d=import_step(str(step));assert len(d.children)==native['occurrences']==count(native['board_sha256']);x,y,X,Y=bounds;b=d.bounding_box();a=[min(x,b.min.X),min(y,-b.max.Y),min(0,b.min.Z)];c=[max(X,b.max.X),max(Y,-b.min.Y),max(1.6,b.max.Z)];G=[v for r in j['paths'].values() for v in r.get('polygon',[])];g=[min(a[0],min(p[0] for p in G)),min(a[1],min(p[1] for p in G)),max(c[0],max(p[0] for p in G)),max(c[1],max(p[1] for p in G))];return access(dict(native_sha256=native['board_sha256'],model_overlay_sha256=native['assembled_sha256'],cad_mm_min=[round(z,4) for z in a],cad_mm_max=[round(z,4) for z in c],installed_nominal_xyz_mm=[round(h-l,4) for h,l in zip(c,a)],insertion_grip_xy_bounds_mm=[round(z,4) for z in g],installed_plus_planar_grips_xy_mm=[round(g[2]-g[0],4),round(g[3]-g[1],4)],positive_z_harness_stroke_review=j['vertical_harness_review'],notes='XY/Z of resolved fitted CAD + carrier, MODULE1 seated. Grip numbers describe temporary access envelope, not that all mated cables fit a box. Vertical connector stroke and housing-specific clearance only, no guaranteed cable bends/strain-relief/cooler/fasteners/lot tolerances.'),proof,fit)
if __name__=='__main__':print(json.dumps(run(*map(Path,sys.argv[1:4]),list(map(float,sys.argv[4:8]))),indent=2))
