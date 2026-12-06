"""Positive hot series seams actual native sheets, separate from the full distributed host FEM.
Equal 3-finger test excitation only, no ideal via shortcut, no battery absorption. 1 A unit-current R; scale I²R externally.
"""
from pathlib import Path
import os,sys,json,gzip,collections
D=Path(__file__).resolve().parent;R=D.parents[1];sys.path.insert(0,str(R/'manufacturing/size25/power'));mode,src,out=sys.argv[1:4]
cases={'run_in':[('Q301.2','U940.'+str(i),1/3) for i in (18,19,20)],'run_out':[('U940.'+str(i),'Q900.3',1/3) for i in (1,2,3)],'motor_to_force':[('U905.6','R960.1',1)],'force_to_motor':[('R960.4','J800.2',1)],'5v_input':[('U500.4','U941.'+str(i),1/3) for i in (18,19,20)],'feed_to_com':[('J201.2','K301.11',1)],'NC_idealdiode':[('K301.12','Q301.3',1)],'NO_charge':[('R116.2','K301.14',1)]}
if '--negative-spine' in sys.argv:cases={'5v_output_to_spine':[('U941.'+str(i),'TP502.1',1/3) for i in (1,2,3)]}
if '--uncut-spine' in sys.argv:cases={'5v_uncut_to_spine':[('U500.4','TP502.1',1)]}
if '--local' in sys.argv:
 cases['5v_input']=[('U500.4','R936.1',1)];cases['5v_load_to_spine']=[('R936.4','TP502.1',1)]
cases={k:v for k,v in cases.items() if k in ('feed_to_com','NC_idealdiode','NO_charge')};cases.update({k:[(a,b,1)] for k,a,b in [('protect','Q301.2','Q900.3'),('run_in','Q900.2','R934.1'),('run_f500','R934.4','F500.1'),('run_servo','R934.4','U510.7'),('motor_to_force','U905.6','R930.1'),('force_to_motor','R930.4','J800.2'),('run_cross','F500.1','U510.7'),('raw_neg','J201.1','R201.1'),('shunt_low','R201.2','Q201.3'),('common_drain','Q201.2','Q202.2'),('servo_out_pre','R510.2','U905.5')]})
if mode=='export':
 import host_copper as h,pcbnew as k
 b=k.LoadBoard(src);pins={p for c in cases.values() for a,e,_ in c for p in (a,e)};n={b.FindFootprintByReference(p.split('.')[0]).FindPadByNumber(p.split('.')[1]).GetNetname() for p in pins};h.export(src,out,nets=n,terminal_refs={p.split('.')[0] for p in pins},all_occurrences=True);sys.exit()
import host_fem as h,numpy as np,scipy.sparse as sp,scipy.sparse.linalg as spl
d=json.load(gzip.open(src));area=float(sys.argv[4]);orig=h.triangle.triangulate;h.triangle.triangulate=lambda i,o:orig(i,o+'q8');result={}
for name,rows in cases.items():
 n=d['pins'][rows[0][0]][0];small={**d,'planes':{q:v for q,v in d['planes'].items() if q.split(':')[0]==n},'pins':{q:v for q,v in d['pins'].items() if v[0]==n},'vias':[v for v in d['vias'] if v[0]==n]};K,p=h.assemble(small,area);K*=1000*.9/(.01724*(1+.00393*60));root=np.arange(K.shape[0]);groups=collections.defaultdict(set)
 for key,num in p.items():groups[key.split('@')[0]].add(num)
 for ids in groups.values():root[list(ids)]=min(ids)
 uq,ci=np.unique(root,return_inverse=True);T=sp.coo_matrix((np.ones(len(root)),(np.arange(len(root)),ci)),shape=(len(root),len(uq))).tocsr();K=(T.T@K@T).tocsr();p={q:ci[j] for q,j in p.items()};fixed=p[rows[0][0]];_,labels=sp.csgraph.connected_components(K,directed=False);mask=labels==labels[fixed];I=np.zeros(len(labels));
 for a,e,i in rows:I[p[a]]+=i;I[p[e]]-=i
 assert np.all(mask[I!=0]);mask[fixed]=False;V=np.zeros(len(labels));V[mask]=spl.spsolve(K[mask][:,mask],I[mask]);res=max(abs((K@V-I)[mask]));assert res<2e-5 and np.all(np.isfinite(V));result[name]={'unit_A':rows,'copper_mohm':float(1000*V@I),'kcl_A':float(res)};print(name,result[name]['copper_mohm'],flush=True)
Path(out).write_text(json.dumps({'board_sha256':d['sha256'],'mesh_area_mm2':area,'case':result},indent=2)+'\n')
