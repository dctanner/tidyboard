"""Original illustrative max-body package solids with metal contacts; no vendor STEP redistributed."""
from pathlib import Path
from build123d import Box,Pos,Align,Compound,Color,export_step
import json
D=Path(__file__).resolve().parent;H=D.parents[1]/'hardware/compact-power/mechanical'
def solid(x,y,z,dx,dy,dz,name,color):
 s=Pos(x,y,z)*Box(dx,dy,dz,align=(Align.CENTER,Align.CENTER,Align.MIN));s.label=name;s.color=Color(*color);return s
for n,dx,dy,h in [('RDG0025A',6.6,7.6,4.1),('VCD0009A',2.7,2.6,2.0)]:
 ps=[]
 if n=='RDG0025A':
  for i in range(1,21):
   j=i if i<=10 else 21-i;end=j in (1,10);x=(-1 if i<=10 else 1)*(2.75 if end else 3.025);y={1:-3.075,10:3.075}.get(j,-2.275+.65*(j-2));ps.append((x,-y,1.0 if end else .50,.45 if end else .30))
  ps += [(0,1.92,2.4,2.52),(0,0,1.8,.51),(0,-1.92,2.4,2.52)]
 else:
  # Conservative marked package, actual contact faces approximate; drawing-derived lands live in the footprint.
  ps=[(-.85,.72,.60,.46),(0,-.35,1.9,.31),(-.75,-1.,.35,.30),(-.25,-1.08,.22,.30),(.25,-1.08,.22,.30),(.75,-1.,.35,.30),(.75,.72,.70,.46),(-.25,.85,.22,.55),(.175,.135,.45,.20)]
 items=[solid(0,0,.08,dx,dy,h-.10,n+' overmold',(.13,.14,.16)),solid(-dx/2+.45,dy/2-.36,h-.02,.25,.15,.02,'pin 1',(.70,.70,.70))]+[solid(x,y,0,w,t,.08,'termination',(.66,.65,.62)) for x,y,w,t in ps];s=Compound(children=items);s.label=n+' engineering package only';export_step(s,H/(n+'-envelope.step'))
