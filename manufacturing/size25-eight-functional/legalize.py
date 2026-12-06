"""Continuous translation of rigid proposed cells. Fix nearest cardinal separating axes; enforce recessed shell datum, rectangular containment plus arc chords. Read native courtyard AABBs, conservative tail/height checks. Not a routed or 3D fit proof."""
import json,sys,itertools,math
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
Gs=json.loads(Path(sys.argv[1]).read_text());W,H=80.,88.;margin=.05

def run(src):
 p=[(n,float(x),float(y),int(q)) for n,x,y,q in (l.split() for l in Path(src).read_text().splitlines())]; N=len(p);nv=4*N+1; a=[];rhs=[]; bounds=[(None,None)]*(2*N)+[(0,None)]*(2*N+1);rs=[]
 def le(d,v):a.append(d);rhs.append(v)
 for i,(n,x,y,q) in enumerate(p):
  e=Gs[n];u,v=e['origin'];R=[]
  for l,A,B,C,D,_ in e['rect']:
   A,C=A-u,C-u;B,D=B-v,D-v
   for _ in range(q):A,B,C,D=-D,A,-B,C
   R.append((l,A,B,C,D))
   for ii in range(16):
    ang=ii*math.pi/8;dx,dy=math.cos(ang),math.sin(ang);h=max(0,dx*W)+max(0,dy*H)+2.5*(1-abs(dx)-abs(dy));le({2*i:dx,2*i+1:dy},h-max(A*dx,C*dx)-max(B*dy,D*dy)-margin)
  rs.append(R)
  for j,vv in [(0,x),(1,y)]:
   le({2*i+j:1,2*N+2*i+j:-1},vv);le({2*i+j:-1,2*N+2*i+j:-1},-vv)
  if e['edge']:
   old,edge=e['edge']; dist=(edge-e['origin'][old%2])*(1 if old<2 else -1); dest=(old+q)%4;t=([W,H][dest]-dist) if dest<2 else dist;bounds[2*i+dest%2]=(t-.02,t+.02)
 for i,(n,x,y,q) in enumerate(p):
  for j in range(i):
   _,X,Y,_=p[j];limits={}
   for l,A,B,C,D in rs[i]:
    for m,E,F,G,I in rs[j]:
     if l!=m:continue
     seps=[(E+X-C-x,0,1,E-C),(A+x-G-X,0,-1,A-G),(F+Y-D-y,1,1,F-D),(B+y-I-Y,1,-1,B-I)];gap,axis,sign,ub=max(seps)
     if gap<12:limits[(axis,sign)]=min(ub-margin,limits.get((axis,sign),1e20))
   for (axis,sign),ub in limits.items():le({2*i+axis:sign,2*j+axis:-sign,nv-1:-1},ub)
 rows=[];cols=[];data=[]
 for t,rr in enumerate(a):
  for c,n in rr.items():rows.append(t);cols.append(c);data.append(n)
 M=coo_matrix((data,(rows,cols)),shape=(len(a),nv));r=linprog([0]*(2*N)+[.005]*(2*N)+[1000],A_ub=M,b_ub=rhs,bounds=bounds,method='highs');
 if not r.success:print(src,'infeasible');return
 with open(str(src)+'.legal','w') as f:
  for i,(n,x,y,q) in enumerate(p):print(n,round(r.x[2*i],6),round(r.x[2*i+1],6),q,file=f)
 print(src,'maximum pair slack',r.x[-1],flush=True)
for s in sys.argv[2:]:run(s)
