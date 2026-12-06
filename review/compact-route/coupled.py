"""Coupled directional plane separation, directly on the registered pad/track graph.
No routing waiver or altered DRC rule. LP trims float until constrained by the
fixed CM5, north/west service mouths, and adjacent rigid terminal islands.
"""
import collections, numpy as np
from scipy.sparse import coo_matrix
from scipy.optimize import linprog

def solve(loc,fn,tt,cons,rigid,D,F,tracks):
 p=list(range(len(loc)))
 def find(i):
  while i!=p[i]:p[i]=p[p[i]];i=p[i]
  return i
 def eq(i,j):p[find(i)]=find(j)
 for i,j in rigid:eq(i,j)
 # If seeking the stage after wide, bind sensitive clearances to their actual
 # input board coordinates (never waive DRC/process/model constraints).
 import os
 if os.environ.get('COMPACT_STABLE')=='1':
  ts={t.m_Uuid.AsString():t for t in tracks}
  for u,r in [('35eb43ac-4d2d-5f58-b433-e92d7e7e66bd','H2'),('427eafa9-951a-5089-9005-3a4906202b79','R109'),('60f14d31-cd0e-57ec-b1e6-865478d23899','J102')]:eq(tt[u][0],fn[r])
  for i,(x,y) in enumerate(loc):
   if 137.0<x<152.8 and 126.0<y<138.0:eq(i,fn['MODULE1'])
 # Group an actual power bay and its through-face routes, not just footprint
 # anchors. The entire shunt / gate transition and XT60 launch stay together.
 for i,(x,y) in enumerate(loc):
  if x>=170.0 and y>=158.0:eq(i,fn['Q201'])
 # Preserve existing serrated launches inside the fixed CM5 core. Select the
 # serviced port by its mouth, independent of what side the mating cell occupies.
 for i,(x,y) in enumerate(loc):
  if x<140 and y<157.7:eq(i,fn['MODULE1'])
 # Preserve fine SI/time-matched sections locally (station grouping only; do
 # not rigidly drag the destination mouth when the span must shorten).
 from scipy.spatial import cKDTree
 bundles=collections.defaultdict(set)
 for t in tracks:
  net=t.GetNetname()
  if net.endswith(('_P','_N')) and net.startswith(('HDMI','USB','PCIE','PCIe')):bundles[(net[:-2],t.GetLayer())].update(tt[t.m_Uuid.AsString()])
 for ids in bundles.values():
  ids=sorted(ids)
  if len(ids)>1:
   tree=cKDTree(loc[ids]);
   for i,j in tree.query_pairs(.60):eq(ids[i],ids[j])
 roots,ix=np.unique([find(i) for i in range(len(loc))],return_inverse=True);n=len(roots);N=4*n+2;dx=4*n;dy=dx+1;lb=np.full(N,-12.);ub=np.full(N,12.);lb[2*n:]=0;ub[dx:]=D;objective=np.zeros(N);objective[dx:]=[-1.e6,-1.05e6];fixed=ix[fn['MODULE1']];lb[fixed*2:fixed*2+2]=0;ub[fixed*2:fixed*2+2]=0;row=[];col=[];val=[];rhs=[];
 def le(coeffs,b):
  j=len(rhs);rhs.append(b)
  for i,w in coeffs:
   if abs(w)>1e-10:row.append(j);col.append(i);val.append(w)
 def tied(a,b):le([(a,1),(b,-1)],0.);le([(a,-1),(b,1)],0.)
 if os.environ.get('COMPACT_FIT')=='1':
  ub[2*ix[fn['U500']]]=.32
 for r in ('J610',):k=2*ix[fn[r]];lb[k]=ub[k]=0.
 for r in ('J611',):k=2*ix[fn[r]]+1;lb[k]=ub[k]=0.
 for r in ('J530','H3'):tied(2*ix[fn[r]],dx)
 for r in ('J201','HDMI1','SW3','J102','H1'):tied(2*ix[fn[r]]+1,dy)
 tied(2*ix[fn['Q201']],dx);tied(2*ix[fn['Q201']]+1,dy)
 # Rigid incidence and plane constraints. Only the tightest bound for a
 # directed pair and projected normal is needed; stationary source is feasible.
 dedup={}
 for i,j,nx,ny,slack in cons:
  a,b=ix[i],ix[j]
  if a==b:continue
  if b<a:a,b,nx,ny=b,a,-nx,-ny
  k=(a,b,round(float(nx),7),round(float(ny),7));dedup[k]=min(dedup.get(k,1e5),slack)
 for (i,j,nx,ny),lim in dedup.items():le([(2*i,-nx),(2*i+1,-ny),(2*j,nx),(2*j+1,ny)],lim)
 # Lipschitz condition between successive stations: don't buckle traces or
 # produce pathological folds; no width change to the original conductor.
 for ids in tt.values():
  for i,j in zip(ids,ids[1:]):
   if ix[i]==ix[j]:continue
   d=max(.05,np.linalg.norm(loc[i]-loc[j])*.32)
   for ax in [0,1]:
    i0=2*ix[i]+ax;j0=2*ix[j]+ax;le([(i0,1),(j0,-1)],d);le([(i0,-1),(j0,1)],d)
 # Keep extant copper bounding insets at the outer edge, original overhang for
 # connectors; if not already an edge feature require at least 1.2 mm to center.
 for i,(x,y) in enumerate(loc):
  for ax,(v,minv,maxv) in enumerate([(x,96.9,188.6),(y,100.,198.7)]):
   k=2*ix[i]+ax
   if v>maxv-12:le([(dx+ax,1.),(k,-1.)],max(0.,maxv-v-1.2))
   if v<minv+12:ub[k]=min(ub[k],max(0.,v-minv-1.2))
 # Minimize displacement error from a distributed compaction (includes both
 # faces). Objective lexicographically prefers retaining the requested outline.
 centers=np.zeros((n,2));np.add.at(centers,ix,loc);counts=np.bincount(ix);centers/=counts[:,None]
 for i,(x,y) in enumerate(centers):
  for ax,g in enumerate([np.clip((x-139.)/38,0,1),np.clip((y-141.)/45.,0,1)]):
   k=2*i+ax;ei=2*n+k;le([(k,1.),(dx+ax,-g),(ei,-1.)],0);le([(k,-1.),(dx+ax,g),(ei,-1.)],0);objective[ei]=min(15.,counts[i]**.5)
 A=coo_matrix((val,(row,col)),shape=(len(rhs),N)).tocsr();print('LP groups',n,'rows',len(rhs),flush=True);res=linprog(objective,A_ub=A,b_ub=rhs,bounds=np.column_stack([lb,ub]),method='highs',options={'time_limit':120.});assert res.success,res.message
 trim=np.round(res.x[dx:],5);print('feasible constrained trim',trim,flush=True);return res.x[:2*n].reshape(-1,2)[ix],trim
