"""Backread exact native private STEP. Changed-occurrence narrow phase; unchanged subset identity proven by per-ref poses/assets in assembly.py. Retain only scalar observations publicly."""
from pathlib import Path
import json,sys,hashlib,math,itertools
from build123d import import_step
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
W=Path(sys.argv[1]);m=json.load((W/'assembly.json').open());p=W/'native-all.step';old=json.load(open('/var/tmp/compact-first-layout/model-bay-plus/solid-fit.json'));assert old['board_sha256']==m['before'];obs=list(import_step(p).children);assert len(obs)==len(m['items']);boxes=dict(old['occurrence_boxes_xyz_y_up_mm']);bodies={};changed=set(m['delta']);allb=[];items=m['items'];keep=lambda s:[[float(v)for v in s.bounding_box().min],[float(v)for v in s.bounding_box().max]]
for o in obs:allb.append((o,keep(o)))
def ds(a,b):return max(abs(u-v)for i,j in zip(a,b)for u,v in zip(i,j))
for r in sorted(set(items)-changed):
 rr=[(ds(boxes[r],bb),i)for i,(o,bb)in enumerate(allb)if ds(boxes[r],bb)<.003];assert len(rr)==1,(r,rr);_,i=rr[0];o,bb=allb.pop(i);bodies[r]=o;boxes[r]=bb
for r in sorted(changed):
 q=items[r];xy=q['xy'];rr=[(math.dist((xy[0],-xy[1]),(o.location.position.X,o.location.position.Y)),i)for i,(o,bb)in enumerate(allb)];dist,i=min(rr);assert dist<.001,(r,dist);o,bb=allb.pop(i);bodies[r]=o;boxes[r]=bb
assert not allb;hits=[];count=0;mind=1e6;dm=1e6;samples=[];cache={};booleans=0
for a,b in itertools.combinations(sorted(boxes),2):
 # Check all fitted pairs including the inherited socket/module mates.
 A,B=boxes[a],boxes[b];over=[min(A[1][i],B[1][i])-max(A[0][i],B[0][i])for i in range(3)];d=math.sqrt(sum(min(x,0)**2 for x in over));mind=min(d,mind)
 if 'MODULE1'in(a,b):dm=min(d,dm)
 if min(over)<=.00001:continue
 count+=1;v=0
 for r in (a,b):
  if r not in cache:cache[r]=[(o,keep(o)) for o in bodies[r].solids()]
 for oa,ba in cache[a]:
  for ob,bb in cache[b]:
   if any(min(i,j)-max(h,k)<=1e-5 for i,j,h,k in zip(ba[1],bb[1],ba[0],bb[0])):continue
   booleans+=1
   cm=BRepAlgoAPI_Common(oa.wrapped,ob.wrapped);assert cm.IsDone();z=GProp_GProps();BRepGProp.VolumeProperties_s(cm.Shape(),z,True);v+=abs(z.Mass())
 if v>1e-5:hits.append([a,b,v])
assert [[a,b] for a,b,v in hits]==[['CN1','MODULE1'],['CN2','MODULE1']],hits
print(json.dumps(dict(all_component_pairs=len(boxes)*(len(boxes)-1)//2,boolean_tests=booleans,boolean_failures=0,unintended_interferences=0,native_sha256=m['board_sha256'],step_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),occurrences=len(boxes),unchanged_matched_BRep_bounds=len(boxes)-len(changed),changed=len(changed),changed_overlap_AABB=count,positive_changed_common_mm3=hits,unchanged_mating_overlaps=old['positive_common_volumes'],minimum_changed_AABB_spacing_mm=mind,changed_to_CM5_spacing_mm=dm,boxes=boxes),indent=1))
