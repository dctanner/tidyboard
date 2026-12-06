"""Analyze actual G6RN trial electrode exports. Same foil/barrel model as review/k301-relay/hot.py, not ampacity."""
import collections, gzip, json, os, sys
from pathlib import Path
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sl
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'hardware/tidyboard/tools'));import host_fem as h
m=float(sys.argv[2]); board=json.load(gzip.open(sys.argv[1])); assert m in (.15,.30) and os.environ['FEM_BARREL_MM']=='.018'
original=h.triangle.triangulate;h.triangle.triangulate=lambda a,o:original(a,o+'q8')
results=[]
for a,z,net in [('J201.2','K301.2','HARNESS_FUSED_POS'),('K301.4','Q301.3','RUN'),('R116.2','K301.3','CHARGE_BAT')]:
    n='/battery/'+net; assert board['pins'][a][0]==board['pins'][z][0]==n
    leg={**board,'planes':{k:g for k,g in board['planes'].items() if k.split(':')[0]==n},'pins':{k:p for k,p in board['pins'].items() if p[0]==n},'vias':[v for v in board['vias'] if v[0]==n]}
    K,pins=h.assemble(leg,m); K*=1000*.90/(.01724*(1+.00393*(80-20))); size=K.shape[0]
    groups=collections.defaultdict(set)
    for pin,idx in pins.items():groups[pin.split('@')[0]].add(idx)
    aliases=np.arange(size)
    for members in groups.values():aliases[list(members)]=min(members)
    nodes,lookup=np.unique(aliases,return_inverse=True); T=sp.coo_matrix((np.ones(size),(np.arange(size),lookup)),shape=(size,len(nodes))).tocsr(); A=(T.T@K@T).tocsr()
    i,j=lookup[pins[a]],lookup[pins[z]]; _,lab=sp.csgraph.connected_components(A,directed=False);assert lab[i]==lab[j]; mask=lab==lab[i];mask[j]=False
    current=np.zeros(len(nodes));current[i]=1.;current[j]=-1.;v=np.zeros(len(nodes));v[mask]=sl.spsolve(A[mask][:,mask],current[mask]);res=max(abs((A@v-current)[mask]));assert res<1e-6
    results.append(dict(net=n,ends=[a,z],hot_mOhm=1000*(v[i]-v[j]),unit_residual_A=res,nodes=size))
print(json.dumps(dict(board=board['sha256'],mesh_triangle_area_mm2=m,barrel_mm='.018',copper_C=80,foil_factor=.90,legs=results),indent=2))
