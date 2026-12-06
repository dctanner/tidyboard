"""Read private native assembly, publish scalar solid-intersection observations only.
Positive-volume intersections only; seats and mated sockets are reported separately.
This nominal check cannot clear open shells, unmodelled harnesses or tolerance stacks.
"""
import csv, hashlib, itertools, json, math, sys
from pathlib import Path
from build123d import import_step
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'review/render-assets'))
from verify_native import rz, flip
from revision import work_lock,count as expected_count
work=Path(sys.argv[1]); lock=json.loads(work_lock(work).read_text());cov=json.loads((work/'coverage.json').read_text());native=json.loads((work/'native-proof.json').read_text());assert native['board_sha256']==cov['board_sha256'];parts=list(import_step(str(work/'native-all.step')).children);bodies={};boxes={}
for r in csv.DictReader((work/'per-ref.csv').open()):
 ref=r['ref'];rec=lock['placements'][ref];back=r['side']=='bottom';dx,dy,dz=rz(flip(rec['offset'],back),float(r['angle_deg']));xy=(float(r['x_mm'])+dx,-float(r['y_mm'])+dy);a=lock['assets'][rec['asset']];label=Path(a['file']).stem.replace('.','_');label='CM5R5-display-soldermask' if ref=='MODULE1' else 'TO-220-render-trim' if rec['asset']=='library:TO-220-3_Vertical' else 'JST-VH-display-tin' if ref=='J401' else label
 p,=[p for p in parts if p.label==label and math.dist(tuple(p.location.position)[:2],xy)<.005 and abs(p.location.position.Z-dz-(0 if back else 1.6))<.15];parts.remove(p);bodies[ref]=p;bb=p.bounding_box();boxes[ref]=(list(bb.min),list(bb.max))
n=expected_count(cov['board_sha256']);assert not parts and len(bodies)==n and set(bodies)==set(lock['placements'])
hits=[];fail=[];count=0;individual={};solid_pairs=0
def candidates(ref):
 if ref not in individual:
  individual[ref]=[]
  for obj in bodies[ref].solids():
   bb=obj.bounding_box();individual[ref].append((obj,list(bb.min),list(bb.max)))
 return individual[ref]
for a,b in itertools.combinations(sorted(bodies),2):
 A,B=boxes[a],boxes[b];over=[min(A[1][i],B[1][i])-max(A[0][i],B[0][i]) for i in range(3)]
 if min(over)<=.00001:continue
 count+=1
 try:
  v=0
  for oa,amin,amax in candidates(a):
   for ob,bmin,bmax in candidates(b):
    if not all(min(amax[i],bmax[i])-max(amin[i],bmin[i])>.00001 for i in range(3)):continue
    solid_pairs+=1;cm=BRepAlgoAPI_Common(oa.wrapped,ob.wrapped);assert cm.IsDone();p=GProp_GProps();BRepGProp.VolumeProperties_s(cm.Shape(),p,True);v+=abs(p.Mass())
  if v>1e-5:hits.append({'refs':[a,b],'common_mm3':round(v,6),'mating_interfaces':bool('MODULE1' in (a,b) and ('CN1' in (a,b) or 'CN2' in (a,b)))})
 except Exception as e:fail.append({'refs':[a,b],'exception':str(e)})
# World-coordinate AABBs conservatively enclose signed/rotated CAD. Keep per occurrence:
# moving a body through a notch cannot be hidden by a favorable carrier bounding box.
print(json.dumps(dict(occurrence_boxes_xyz_y_up_mm=boxes,board_sha256=cov['board_sha256'],overlay_sha256=cov['assembled_sha256'],native_assembly_sha256=hashlib.sha256((work/'native-all.step').read_bytes()).hexdigest(),occurrences=n,total_pairs=n*(n-1)//2,overlapping_aabb_pairs=count,solid_box_pairs_tested=solid_pairs,volume_method='Sum of intersections of registered closed solid pairs; not a union if the source uses overlapping solids.',positive_common_volumes=hits,boolean_failures=fail,limitations='Nominal private component BReps only. Not a contact, tolerance, guaranteed non-interference or release test. Open/degenerated surfaces and omitted mating/case/harness parts limit completeness.'),indent=2))
