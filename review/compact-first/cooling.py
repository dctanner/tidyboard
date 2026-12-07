"""Register a real optional Argo sink to the actual installed CM5's bores & lid.
TIM offsets are clearance sensitivities, not a spec. Private solids never exported.
"""
from pathlib import Path
import gzip, hashlib, itertools, json, math, sys
from build123d import import_step, Axis, GeomType
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps

D=Path(__file__).resolve().parent; R=D.parents[1]
J=lambda p:json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
source, output=map(Path,sys.argv[1:3]);hybrid=Path(sys.argv[3]) if len(sys.argv)==4 else None;assert H(source)=='f5445201cdba04d7546f38b97e9104c16778ff5fc1eb8cdeb196c4ce7a7e381d'
sink,=import_step(str(source)).solids(); print('Imported accessory',flush=True)
if hybrid:
    model=J(hybrid/'fitted.json');lock={'step_sha256':model['step_sha256']};assembly=hybrid/'native-all.step';assert model['board_sha256']==H(R/'hardware/compact-hybrid/tidyboard.kicad_pcb')
else:
    lock=J(R/'review/compact-route/native/base/source-lock.json');assembly=Path(lock['private_artifact_dir'])/'native-all.step'
assert H(assembly)==lock['step_sha256'];mod,=[p for p in import_step(str(assembly)).children if p.label=='CM5R5-display-soldermask'];print('Imported installed module',flush=True)

def bounds(s):
    b=s.bounding_box(); return tuple(b.min),tuple(b.max)

def intersections(a,b):
    return all(min(a[1][i],b[1][i])-max(a[0][i],b[0][i])>1.e-5 for i in range(3))

def bores(s):
    points={(round(f.axis_of_rotation.position.X,4),round(f.axis_of_rotation.position.Y,4)) for f in s.faces().filter_by(GeomType.CYLINDER) if abs(f.radius-1.35)<.0002 and abs(f.axis_of_rotation.direction.Z)>.99}; assert len(points)==4,points
    return sorted(points)

def center(points):return [sum(c)/len(c) for c in zip(*points)]

sols=[(s,bounds(s)) for s in mod.solids()];assert len(sols)==1076
substrate,bb=max(sols,key=lambda r:math.prod(r[1][1][i]-r[1][0][i] for i in (0,1)));cap,cb=min(sols,key=lambda r:r[1][0][2]); assert abs((cb[1][0]-cb[0][0])*(cb[1][1]-cb[0][1]))>40
bo,bi=bores(sink),bores(substrate);ox,oy=center(bo);ix,iy=center(bi);pocket,=[f for f in sink.faces().filter_by(GeomType.PLANE) if f.normal_at().Z>.99 and 250<f.area<270]; px,py,pz=pocket.center();sx,sy=map(lambda i:(cb[0][i]+cb[1][i])/2,(0,1)); options=[]
for angle in [0,180]:
    sign=1 if angle==0 else -1
    shift=(ix-sign*ox,iy-sign*oy,cb[0][2]-pz);xy=sorted((sign*x+shift[0],sign*y+shift[1]) for x,y in bo)
    if max(math.dist(a,b) for a,b in zip(xy,bi))<.05:options.append((math.hypot(sign*px+shift[0]-sx,sign*py+shift[1]-sy),angle,shift))
err,angle,shift=min(options);assert err<1,options
registered=sink.rotate(Axis.Z,angle).translate(shift);print('Bore/lid registered',err,angle,flush=True)
# Across these boards MODULE1 has identical pose, model and mating interfaces.
mods={};cases=[]
for name in (('hybrid',) if hybrid else ('base','bay','bay-increment','power')):
    if name=='hybrid':boxes=model['boxes'];native=model['board_sha256'];step=model['step_sha256']
    elif name=='power':
        s=J(R/'review/compact-power/data/solid.json'); boxes=s['boxes'];native=s['native_sha256']; step=s['step_sha256']
    else:
        s=J(R/'review/compact-route/native'/name/'solid-fit.json.gz');boxes=s['occurrence_boxes_xyz_y_up_mm'];native=s['board_sha256'];step=s['native_assembly_sha256']
    # All four reviewed CM5R5s are at the same position/orientation (CAD & axis receipts).
    assert all(abs(x-y)<.0001 for a,b in zip(bounds(mod),boxes['MODULE1']) for x,y in zip(a,b));mods[name]=(native,step,boxes)
for gap in (0.,.25,.5,.75,1.):
    s=registered.translate((0,0,-gap)); b=bounds(s);common=0.;hits=0
    for a,ab in sols:
        if intersections(b,ab):
            cm=BRepAlgoAPI_Common(s.wrapped,a.wrapped);assert cm.IsDone();v=GProp_GProps();BRepGProp.VolumeProperties_s(cm.Shape(),v,True);vol=abs(v.Mass()); common+=vol;hits+=vol>1.e-6
    boards={}
    for name,(native,step,boxes) in mods.items():
        other=sorted(ref for ref,ab in boxes.items() if ref!='MODULE1' and intersections(b,ab))
        near=min((math.hypot(max(ab[0][0]-b[1][0],b[0][0]-ab[1][0],0),max(ab[0][1]-b[1][1],b[0][1]-ab[1][1],0)),r) for r,ab in boxes.items() if r!='MODULE1' and min(ab[1][2],b[1][2])>max(ab[0][2],b[0][2]));Z=max(1.6,max(a[1][2]for a in boxes.values()),b[1][2])-min(0,min(a[0][2]for a in boxes.values()),b[0][2]); boards[name]=dict(native=native,assembly_step=step,other_AABB_overlap=other,nearest_in_slab_XY_mm_ref=near,with_sink_external_Z_mm=Z)
    cases.append(dict(assumed_lid_to_pocket_mm=gap,overlap_CM5_mm3=round(common,6),CM5_solids_intersected=hits,boards=boards)); print('gap',gap,common,flush=True)
output.write_text(json.dumps(dict(source_sha256=H(source),baseline_assembly_sha256=lock['step_sha256'],module_bores=len(bi),raw_sink_to_installed_pretranslate_deg_Z=angle,pocket_to_lid_XY_centroid_error_mm=err,cases=cases,limits='Registration sensitivity only; private real solids. AABB clear of other bodies is conservative; overlap is not proof of collision. No TIM/contact/pressure/fastener/assembled stack tolerance, fan, airflow or cooling performance qualification.'),indent=2)+'\n')
