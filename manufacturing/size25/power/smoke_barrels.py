"""Electrostatic/DC geometry pipeline sanity only, never a load rating. Run AFTER smoke.py.
Native python: smoke_barrels.py export /scratch/8L-smoke. FEM Python: ... solve /scratch/8L-smoke
"""
import sys,gzip,json,copy
from pathlib import Path
mode,root=sys.argv[1:];f=Path(root)/'witness-power-copper.json.gz'
if mode=='export':
    import host_copper
    host_copper.export(Path(root)/'witness.kicad_pcb',f,nets={'GND'},terminal_refs={'T1','T2'});sys.exit()
assert mode=='solve';import numpy as np,scipy.sparse as sp,scipy.sparse.linalg as spl
from host_fem import assemble
d=json.load(gzip.open(f));assert d['stack']=='JLC08161H-3313' and len(d['thickness'])==8 and set(d['planes'])=={f'GND:{i}' for i in range(8)} and {d['pins'][f'T{i}.1'][1] for i in (1,2)}=={0,7};
def probe(x):
    K,p=assemble(x,.012);a,b=p['T1.1'],p['T2.1'];_,labels=sp.csgraph.connected_components(K,directed=False)
    if labels[a]!=labels[b]:return None
    take=labels==labels[a];take[a]=False;I=np.zeros(K.shape[0]);I[b]=1;I[a]=-1;D=np.zeros(K.shape[0]);D[take]=spl.spsolve(K[take][:,take],I[take]);assert max(abs((K@D-I)[take]))<.00002
    return float(D[b]*.01724/1000) # dimensionless shape resistance times rho_Cu ohm-mm at 20C
r=probe(d);assert r is not None and .01<r<1,r
for i in (5,6):
    negative={**d,'planes':{q:s for q,s in d['planes'].items() if q!=f'GND:{i}'}};assert probe(negative) is None,'missing late interior sheet still conducted'
print(json.dumps(dict(nonproduct=True,all_eight_sheets_connected_Ohm=r,deleted_L6_or_L7='open',port_source_layers=[0,7],foil_mm=d['thickness'],scaled_through_barrel_stack_mm=1.6),indent=2))
