"""Make original STEP solids of split insulating enclosure lips (not PCB components).
Check ACTUAL fitted STEP occurrence geometry on both sides — not just XY boxes.
The pieces are mating features to integrate into chassis lid/base, NOT standalone
structural hardware. STEP contains lips only, never the restricted fitted assets.
"""
import itertools,json,sys,hashlib
from pathlib import Path
from build123d import Box,Pos,Align,Compound,export_step,import_step
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
J,W,O=map(Path,sys.argv[1:4]);j=json.load(open(J));cov=json.load(open(W/'coverage.json'));assert j['board_sha256']==cov['board_sha256'];body=import_step(str(W/'native-all.step'));assert len(body.children)==248;ob=[]
for ref in body.children:
 b=ref.bounding_box();ob.append((ref,[*b.min],[*b.max]))
parts=[];hits=[];tests=0
for shoe in j['shoes']:
 r=shoe['port'];sgn=shoe['flank'];bits=[]
 for xy in shoe['boxes_xyxyzz_mm']:
  x,y,X,Y,z,Z=xy;bits.append(Pos(x,-Y,z)*Box(X-x,Y-y,Z-z,align=(Align.MIN,Align.MIN,Align.MIN)))
 for idx in [0,2]:
  shape=bits[idx]+bits[idx+1];shape.label=f'{r}_{sgn}_{"base" if not idx else "lid"}';parts.append(shape);bb=shape.bounding_box();lo=list(bb.min);hi=list(bb.max)
  for obj,amin,amax in ob:
   if any(min(hi[i],amax[i])-max(lo[i],amin[i])<=.00001 for i in range(3)):continue
   tests+=1;cm=BRepAlgoAPI_Common(shape.wrapped,obj.wrapped);assert cm.IsDone();prop=GProp_GProps();BRepGProp.VolumeProperties_s(cm.Shape(),prop,True);v=abs(prop.Mass());
   if v>1e-5:hits.append(dict(shoe=shape.label,occurrence=obj.label,overlap_mm3=v))
clip=Compound(children=parts);clip.label='SPLIT_CHASSIS_LIPS_NOT_LOAD_QUALIFIED';export_step(clip,str(O));assert len(import_step(str(O)).children)==len(parts);print(json.dumps(dict(native_sha256=j['board_sha256'],overlay_sha256=cov['assembled_sha256'],support_step_sha256=hashlib.sha256(O.read_bytes()).hexdigest(),nominal_occurrence_pairs=len(ob)*len(parts),aabb_overlap_pairs=tests,boolean_test_failures=0,common_volumes=hits,case_features=len(parts),limitations='Not a housing model. Axial/racking retention relies on an opposed perimeter chassis plus M3 posts. No guarantee under insertion force, heating, tolerance, gasket wear or screw preload.'),indent=2));assert not hits
