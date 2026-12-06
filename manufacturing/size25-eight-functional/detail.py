"""Resolve conservative AABB conflicts by minimal local translation except the launch/module island. Keep same-cell registered overlaps rigid. Source chamfered bodies are conservatively boxed, no component scaling/deletion or arbitrary Z swap."""
from pathlib import Path
import sys,itertools,json,math
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

def solve(src,gs):
 rr={};refg={};qg={};pos={};module='module-north';fixed=set();edge={};
 for row in Path(src).read_text().splitlines():
  g,x,y,q=row.split();u,v=gs[g]['origin'];x,y=float(x),float(y);q=int(q);qg[g]=q;pos[g]=(x,y)
  for l,a,b,c,d,r in gs[g]['rect']:
   a,c=a-u,c-u;b,d=b-v,d-v
   for _ in range(q):a,b,c,d=-d,a,-b,c
   rr.setdefault(r,set()).add((l,a+x,b+y,c+x,d+y));refg[r]=g
  if g==module:fixed.update(gs[g]['refs'])
  if gs[g]['edge']:
   d,_=gs[g]['edge'];r=next(r for r in gs[g]['refs'] if r in ('J611','J610','J530','HDMI1','J201'));edge[r]=(q+d)%2
 ns=list(rr);N=len(ns);V=4*N+1;idx={r:i for i,r in enumerate(ns)};bounds=[(-8,8)]*(2*N)+[(0,None)]*(2*N+1);ds=[];ys=[]
 def le(d,y):ds.append(d);ys.append(y)
 for i,r in enumerate(ns):
  for j in [0,1]:
   if r in fixed or edge.get(r)==j:bounds[2*i+j]=(0,0)
   for s in [-1,1]:le({2*i+j:s,2*N+2*i+j:-1},0)
  for l,a,b,c,d in rr[r]:
   for k in range(16):
    t=k*math.pi/8;dx,dy=math.cos(t),math.sin(t);limit=max(0,dx*80)+max(0,dy*88)+2.5*(1-abs(dx)-abs(dy));le({2*i:dx,2*i+1:dy},limit-max(a*dx,c*dx)-max(b*dy,d*dy)-.025)
 for r,s in itertools.combinations(ns,2):
  i,j=idx[r],idx[s];limits={};same=refg[r]==refg[s]
  for l,a,b,c,d in rr[r]:
   for L,A,B,C,D in rr[s]:
    if l!=L:continue
    gap,axis,sign=max([(A-c,0,1),(a-C,0,-1),(B-d,1,1),(b-D,1,-1)]);
    if gap>16.1:continue
    if same and gap<.03:
     for axis in (0,1):
      for sign in (-1,1):limits[(axis,sign)]=min(0,limits.get((axis,sign),1e99))
    else:limits[(axis,sign)]=min(gap-.03,limits.get((axis,sign),1e99))
  for (axis,sign),ub in limits.items():le({2*i+axis:sign,2*j+axis:-sign,V-1:-1},ub)
 I=[];J=[];A=[]
 for t,d in enumerate(ds):
  for c,n in d.items():I.append(t);J.append(c);A.append(n)
 res=linprog([0]*(2*N)+[.005]*(2*N)+[10000],A_ub=coo_matrix((A,(I,J)),shape=(len(ds),V)),b_ub=ys,bounds=bounds,method='highs');
 if not res.success:print(src,'infeasible',flush=True);return
 off={r:[round(res.x[2*i],6),round(res.x[2*i+1],6)] for i,r in enumerate(ns) if max(abs(res.x[2*i]),abs(res.x[2*i+1]))>1e-5};Path(str(src)+'.offset').write_text(json.dumps(off,indent=1));print(src,'overlap slack',res.x[-1],'offset refs',len(off),'sum abs',sum(abs(i) for d in off.values() for i in d),flush=True)
if __name__=='__main__':
 gs=json.loads(Path(sys.argv[1]).read_text());
 for src in sys.argv[2:]:solve(src,gs)
