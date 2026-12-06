"""Quarantined whole-board joined-path comparison; accepts only the two reviewed native SHAs.
Port the exact source/sink currents (not solved voltages) from the control's branch contract.
Only the TE terminal identities change. No production solver population exemptions.
"""
import argparse
from collections import defaultdict
from pathlib import Path
import gzip
import hashlib
import json
import os
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
# These are the six-layer registered-foil and joined-power kernels, not the legacy host-only kernel.
sys.path.insert(0, str(ROOT/'manufacturing/size25/power'))
CONTROL = 'fc8a07c546285d876cad1a3d0f1eba0ed5c3009cfdfbfa03d3549a4eac1c081a'
TRIAL = '53d6a03e4efee7a93f5da9067c3271925eff8fcc24d1da25c8d7d4e25617035d'
TRANSFER = {'K301.11':'K301.4','K301.12':'K301.3','K301.14':'K301.5'}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['export','solve']); p.add_argument('src',type=Path); p.add_argument('out',type=Path); p.add_argument('mesh',type=float,nargs='?'); a=p.parse_args()
    historical=json.load(gzip.open(HERE.parent/'harness-fuse/proof/joined_power-.15.json.gz'))
    if not __debug__: raise SystemExit('refuse optimized Python')
    assert historical['board_sha256']==CONTROL and historical['barrel_mm']==.018 and os.environ['FEM_BARREL_MM']=='.018'
    if a.action=='export':
        sha=hashlib.sha256(a.src.read_bytes()).hexdigest()
    else:
        d=json.load(gzip.open(a.src)); sha=d['sha256']
    assert sha in (TRIAL,CONTROL)
    pins = TRANSFER if sha==TRIAL else {}
    case={mode:{r['net']:[(pins.get(i,i),pins.get(j,j),amps) for i,j,amps in r['branches']] for r in rows} for mode,rows in historical['case'].items()}
    nets={n for rows in case.values() for n in rows}; refs={p.split('.')[0] for rows in case.values() for bs in rows.values() for i,j,_ in bs for p in (i,j)}
    if a.action=='export':
        import host_copper as hc
        hc.export(str(a.src),str(a.out),nets=nets,terminal_refs=refs,all_occurrences=True); return
    import host_fem as h
    import numpy as np
    import scipy.sparse as sp
    import scipy.sparse.linalg as sl
    tri=h.triangle.triangulate; h.triangle.triangulate=lambda inp,opt:tri(inp,opt+'q8')
    res={'board_sha256':sha,'stack':d['stack'],'area_mm2':a.mesh,'barrel_mm':.018,'case':{c:[] for c in case}}
    assert a.mesh in (.30,.15)
    for n in sorted(nets):
        chunk = {**d,'planes':{q:v for q,v in d['planes'].items() if q.split(':')[0]==n},'pins':{q:v for q,v in d['pins'].items() if v[0]==n},'vias':[v for v in d['vias'] if v[0]==n]}
        K,pin=h.assemble(chunk,a.mesh); K*=1000*.90/(.01724*(1+.00393*60)); groups=defaultdict(set)
        for key,ix in pin.items(): groups[key.split('@')[0]].add(ix)
        equiv=np.arange(K.shape[0]);
        for ids in groups.values(): equiv[list(ids)]=min(ids)
        unique,ci=np.unique(equiv,return_inverse=True); T=sp.coo_matrix((np.ones(len(ci)),(np.arange(len(ci)),ci)),shape=(len(ci),len(unique))).tocsr(); A=(T.T@K@T).tocsr(); _,lab=sp.csgraph.connected_components(A,directed=False)
        for mode,rows in case.items():
            if n not in rows: continue
            branches=rows[n]; I=np.zeros(len(unique)); V=np.zeros(len(unique)); anchor=ci[pin[branches[0][0]]]; mask=lab==lab[anchor]
            for i,j,amps in branches:
                assert d['pins'][i][0]==d['pins'][j][0]==n and lab[ci[pin[i]]]==lab[ci[pin[j]]]==lab[anchor]
                I[ci[pin[i]]]+=amps; I[ci[pin[j]]]-=amps
            mask[anchor]=False; V[mask]=sl.spsolve(A[mask][:,mask],I[mask]); err=float(np.max(abs((A@V-I)[mask]))); assert np.isfinite(err) and err<.00002
            res['case'][mode].append(dict(net=n,branches=branches,max_residual_A=err,sheet_loss_W=float(V@I),actual_drop_mV=[round(1000*(V[ci[pin[i]]]-V[ci[pin[j]]]),4) for i,j,_ in branches]))
    a.out.write_text(json.dumps(res,indent=1)+'\n')

if __name__=='__main__': main()
