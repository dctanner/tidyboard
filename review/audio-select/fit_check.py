"""Run with build123d CAD python in the private STEP workspace. Compare identical 257 base occurrences and new ones, including mode link. Only numbers are public."""
import sys,json,gzip,itertools,math,hashlib
from pathlib import Path
from build123d import import_step,export_step,Box,Align
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
W=Path(sys.argv[1]);box=lambda o:[list(o.bounding_box().min),list(o.bounding_box().max)];
if len(sys.argv)>2 and sys.argv[2]=='envelope':export_step(Box(3.5,4.4,1.2,align=(Align.CENTER,Align.CENTER,Align.MIN)),W/'DYY-envelope.step');sys.exit()
J=json.load(open(W/'items.json'));prior=json.load(gzip.open('review/lowz-select/evidence/solid.json.gz'))['boxes'];obj=import_step(W/'native-all.step');left={i:(o,box(o)) for i,o in enumerate(obj.children)};bx={};solid={}
for r,t in J['items'].items():
 if r in J['changed']:continue
 b=prior[r];ids=[i for i,(_,bb) in left.items() if max(abs(x-y) for l,ll in zip(b,bb) for x,y in zip(l,ll))<.003];assert len(ids)==1,(r,ids);solid[r],bx[r]=left.pop(ids[0])
for r in J['changed']:
 x,y=J['items'][r]['xy'];ids=[i for i,(o,b) in left.items() if math.dist([x,-y],[o.location.position.X,o.location.position.Y])<.002];assert len(ids)==1,(r,ids);solid[r],bx[r]=left.pop(ids[0]);
assert not left;coll=[];checks=0;matches=[]
for a,b in itertools.combinations(sorted(bx),2):
 if a not in J['changed'] and b not in J['changed']:continue
 if any(min(A,B)-max(x,y)<=1e-5 for x,y,A,B in zip(bx[a][0],bx[b][0],bx[a][1],bx[b][1])):continue
 checks+=1;c=BRepAlgoAPI_Common(solid[a].wrapped,solid[b].wrapped);assert c.IsDone();g=GProp_GProps();BRepGProp.VolumeProperties_s(c.Shape(),g,True);v=abs(g.Mass());matches.append([a,b,round(v,6)]);
 if v>1e-5:coll.append([a,b,v])
z=[min(q[0][2] for q in bx.values()),max(q[1][2] for q in bx.values())];print(json.dumps(dict(overlay_board_sha256=J['board_sha256'],step_sha256=hashlib.sha256((W/'native-all.step').read_bytes()).hexdigest(),boxes=bx,native_sha256=J['board_sha256'],occurrences=len(bx),unchanged_bbox_registered=len(prior),added_boxes={r:bx[r] for r in J['changed']},new_pair_boolean_tests=checks,boolean_results=matches,unintended_clashes=coll,z_range=z,z_span=z[1]-z[0],models_substituted=J['notes'],case='R1000 fitted worst population; no speaker/cable/boot/case in PCB span; inherited STEP includes CM5R5'),indent=2));assert not coll
