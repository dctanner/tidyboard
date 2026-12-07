"""Exact DC port reduction of the inherited triangular/barrel FEM (no fitted R or route-length proxy)."""
from pathlib import Path
import gzip,json,sys
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl
sys.path.insert(0,str(Path.cwd()/'manufacturing/size25/power')); import host_fem as h
W=Path(sys.argv[1]); area=sys.argv[2]; d=json.load(gzip.open(W/'joint.gz')); orig=h.triangle.triangulate
h.triangle.triangulate=lambda inp,opts:orig(inp,opts+'q8')
K,p=h.assemble(d,float(area)); K*=1000*.9/(.01724*(1+.00393*60)); nodes=sorted(set(p.values())); T=np.array(nodes);ids={k:nodes.index(v) for k,v in p.items()}
_,lab=sp.csgraph.connected_components(K,directed=False); inner=np.isin(lab,lab[T]);inner[T]=False
B=K[inner][:,T].tocsc(); A=K[T][:,T].toarray(); lu=spl.splu(K[inner][:,inner].tocsc())
# Never allocate a dense full-mesh inverse. Schur complement per driven land.
for i in range(len(T)): A[:,i]-=B.T@lu.solve(B[:,i].toarray().ravel())
res=np.max(abs(A.sum(axis=1))); assert res<1e-5 and np.max(abs(A-A.T))<1e-6,(area,res)
np.savez(W/('ports'+area+'.npz'),A=A,ids=json.dumps(ids),size=K.shape[0],nets=json.dumps({k:d['pins'][k][0] for k in ids}),fb=d['fb_upper_ohm']);print(area,K.shape,len(T),'port reduction row sum S',res,flush=True)
