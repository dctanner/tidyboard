"""Nominal split-case backup geometry, never imply a qualified insertion force.
Construct native-coordinate lips and intersect with the real 247-occurrence STEP.
"""
from pathlib import Path
import sys,json,hashlib
from build123d import Pos,Box,Align,Compound,export_step,import_step
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
W,J,O=map(Path,sys.argv[1:]);h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();sh=json.load(open(J));hybrid=(W/'fitted.json').is_file();m=json.load(open(W/('fitted.json' if hybrid else 'native-proof.json')));assert sh['board_sha256']==m['board_sha256'];body=import_step(str(W/'native-all.step'));items=[]
for q in body.children:
 bb=q.bounding_box();items.append((q,list(bb.min),list(bb.max)))
assert len(items)==(m['count'] if hybrid else m['occurrences'])==(263 if hybrid else 247);
if hybrid:assert m['step_sha256']==h(W/'native-all.step')
parts=[];hits=[];tests=0
for shoe in sh['shoes']:
 pieces=[]
 for x,y,X,Y,z,Z in shoe['boxes_xyxyzz_mm']:pieces.append(Pos(x,-Y,z)*Box(X-x,Y-y,Z-z,align=(Align.MIN,Align.MIN,Align.MIN)))
 for n in (0,2):
  p=pieces[n]+pieces[n+1];p.label=f"{shoe['port']}_{shoe['flank']}_{n}";parts.append(p);bb=p.bounding_box();a=list(bb.min);b=list(bb.max)
  for q,c,d in items:
   if min(min(b[i],d[i])-max(a[i],c[i])for i in range(3))<=.00001:continue
   tests+=1;v=BRepAlgoAPI_Common(p.wrapped,q.wrapped);assert v.IsDone();prop=GProp_GProps();BRepGProp.VolumeProperties_s(v.Shape(),prop,True)
   if abs(prop.Mass())>1e-5:hits.append([p.label,q.label,abs(prop.Mass())])
clip=Compound(children=parts);clip.label='BACKUP_LIPS_NOMINAL_ONLY';export_step(clip,str(O));print(json.dumps(dict(native_sha256=sh['board_sha256'],assembly_STEP_sha256=h(W/'native-all.step'),backup_STEP_sha256=h(O),total_occurrence_pairs=len(items)*len(parts),boolean_pairs=tests,common_volumes=hits,unavailable_flanks=sh['unavailable_flanks'],note='No real enclosure, preload, shock, insertion-force or cable strain-relief test.'),indent=2))
