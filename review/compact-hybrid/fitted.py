"""Independent native STEP back-read; each target box must register to exactly one expected translated/reflected qualified local body. Test all 34,453 pairs by broad/narrow phase; export private nominal component/mated access screens, not release."""
import itertools,json,sys,hashlib,math
from pathlib import Path
from build123d import import_step
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
W,C=map(Path,sys.argv[1:3]);H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();E=json.loads((W/'expected.json').read_bytes());m=json.loads((W/'assembly.json').read_bytes());reg=json.loads((C/'register.json').read_bytes());fit=json.loads((C/'fit.json').read_bytes());assert m['board_sha256']==reg['board_sha256'];expected=set(E);boxes={};parts={};solids={};bad=[];count=hits=checks=0
box=lambda o:(tuple(o.bounding_box().min),tuple(o.bounding_box().max));hit=lambda a,b:all(min(a[1][i],b[1][i])-max(a[0][i],b[0][i])>1e-5 for i in range(3))
for obj in import_step(W/'native-all.step').children:
 bb=box(obj);opts=[n for n in expected if max(abs(i-j)for a,b in zip(bb,E[n])for i,j in zip(a,b))<.001];assert len(opts)==1,(bb,opts,obj.label);n,=opts;expected.remove(n);parts[n]=obj;boxes[n]=bb
assert not expected and len(parts)==263 and parts['MODULE1'].label=='CM5R5-display-soldermask'
for a,b in itertools.combinations(sorted(parts),2):
 count+=1
 if not hit(boxes[a],boxes[b]):continue
 hits+=1;v=0
 for n in (a,b):
  if n not in solids:solids[n]=[(s,box(s))for s in parts[n].solids()]
 for s,bb in solids[a]:
  for t,cc in solids[b]:
   if not hit(bb,cc):continue
   checks+=1;c=BRepAlgoAPI_Common(s.wrapped,t.wrapped);assert c.IsDone();p=GProp_GProps();BRepGProp.VolumeProperties_s(c.Shape(),p,True);v+=abs(p.Mass())
 if v>1e-5:bad.append((a,b,round(v,6)))
x,y,X,Y=reg['outline']['bounds_mm'];x=min(x,*[a[0]for a,b in boxes.values()]);X=max(X,*[b[0]for a,b in boxes.values()]);y=min(y,*[-b[1]for a,b in boxes.values()]);Y=max(Y,*[-a[1]for a,b in boxes.values()]);Z=max(1.6,*[b[2]for a,b in boxes.values()]);z=min(0,*[a[2] for a,b in boxes.values()]);G=[p for f in fit['paths'].values() for p in f.get('polygon',[])];(W/'fitted.json').write_text(json.dumps(dict(board_sha256=m['board_sha256'],step_sha256=H(W/'native-all.step'),overlay_sha256=m['overlay'],count=len(boxes),component_pairs=count,positive_aabb_pairs=hits,occ_boolean_pairs=checks,overlap_volumes_mm3=bad,nominal_installed_xyz_mm=[X-x,Y-y,Z-z],incl_access_xy_mm=[max(X,*[p[0]for p in G])-min(x,*[p[0]for p in G]),max(Y,*[p[1]for p in G])-min(y,*[p[1]for p in G])],plug_objections=fit['objections'],boxes=boxes),indent=1)+'\n');assert [z[:2]for z in bad]==[('CN1','MODULE1'),('CN2','MODULE1')],bad
