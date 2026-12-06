"""Match actual native STEP occurrences by frozen world bounding boxes, then test all new K301 neighbor solids."""
import json,sys,hashlib,math
from pathlib import Path
from build123d import import_step
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
root=Path(__file__).resolve().parents[2];p=Path(sys.argv[1]);ref=json.loads((root/'review/harness-fuse/proof/solid-fit.json').read_text()); parts=list(import_step(str(p/'native-all.step')).children); assert len(parts)==247; bb={}
for i,f in enumerate(parts):
 b=f.bounding_box();bb[i]=(list(b.min),list(b.max))
used=set();actual={};maxerr=0
for r,ab in ref['occurrence_boxes_xyz_y_up_mm'].items():
 if r=='K301':continue
 cand=[(max(abs(a-c) for A,C in zip(ab,v) for a,c in zip(A,C)),i) for i,v in bb.items() if i not in used];err,i=min(cand);assert err<.004,(r,err);used.add(i);actual[r]=i;maxerr=max(err,maxerr)
i,=set(bb)-used;assert '1393280-6' in parts[i].label;relay=parts[i];lo,hi=bb[i];assert abs(hi[2]-1.5534-9.9)<.001 and abs(lo[2]-1.5534+2.8)<.001;tested=[];near=[]
for r,j in actual.items():
 a,b=bb[j];
 if all(min(hi[k],b[k])>max(lo[k],a[k])+.00001 for k in range(3)):
  vol=0.;near.append(r)
  for s in parts[j].solids():
   for q in relay.solids():
    cm=BRepAlgoAPI_Common(q.wrapped,s.wrapped);assert cm.IsDone();gp=GProp_GProps();BRepGProp.VolumeProperties_s(cm.Shape(),gp,True);vol+=abs(gp.Mass())
  tested.append([r,vol]);
assert not any(v>1e-5 for r,v in tested);print(json.dumps({'native_step_sha256':hashlib.sha256((p/'native-all.step').read_bytes()).hexdigest(),'native_count':len(parts),'unchanged_boxes':len(actual),'max_unchanged_corner_component_error_mm':maxerr,'relay_solid_count':len(relay.solids()),'relay_label':relay.label,'relay_bbox_xyz_y_up_mm':[lo,hi],'intersecting_K301_candidate_AABBs':near,'overlap_volumes_mm3':tested,'reference_unchanged_nominal_mating_overlaps':ref['positive_common_volumes'],'notes':'No case, tolerance, service, lead-trim, enclosure, harness or thermal approval.'},indent=2))
