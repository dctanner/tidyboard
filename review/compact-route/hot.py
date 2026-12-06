"""Same native hot-foil and hot-barrel model and explicit terminal currents on
baseline and both layout-only variants. No component or harness loss savings
claimed. Separate positive feed and isolated RAW_NEG/shunt/BMS/GND return.
"""
from pathlib import Path
import sys,json,gzip,collections,math,os
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'manufacturing/size25/power'));m,src,out=sys.argv[1:4];cases={}
for name,i5,motor in [('mobile_steady',4.5,2.5),('mobile_1s',4.5,3),('usb_priority_steady',7,1.4),('usb_priority_1s',7,2),('baseline_steady',8.5,2),('baseline_1s',8.5,3)]:
 bias=.020;bleed=.045;servo=motor+bleed;five=5.25*i5/(.85*9.7);v=12.25*servo/(.85*9.7);pack=five+v+bias
 cases[name]=[('J201.2','K301.11',pack),('K301.12','Q301.3',pack),('Q301.2','Q900.3',pack),('Q900.2','F500.1',five),('F500.2','U500.2',five),('Q900.2','U510.7',v),('Q900.2','TP902.1',bias),('U510.11','R510.1',servo),('R510.2','U905.5',servo),('U905.6','J800.2',motor),('U905.6','R921.1',bleed),('J800.1','U510.9',motor),('R921.2','U510.9',bleed),('U510.9','Q202.3',v),('U500.3','Q202.3',five),('TP901.1','Q202.3',bias),('Q202.2','Q201.2',pack),('Q201.3','R201.2',pack),('R201.1','J201.1',pack)]
cases['charge_only']=[('J401.1','Q101.2',3),('Q101.3','Q102.3',3),('Q102.2','R105.1',3),('R105.2','U101.2',1.5),('R105.2','U101.3',1.5),('U101.24','L101.1',1.2),('U101.1','L101.1',1.2),('L101.2','R116.1',2.4),('R116.2','K301.14',2.4),('K301.11','J201.2',2.4),('J201.1','R201.1',2.4),('R201.2','Q201.3',2.4),('Q201.2','Q202.2',2.4),('Q202.3','U101.25',2.4),('U101.25','J401.2',3.)]
allpins={p for rr in cases.values() for a,b,i in rr for p in (a,b)}
if m=='export':
 import pcbnew as k,host_copper as h
 b=k.LoadBoard(str(Path(src).resolve()));N={b.FindFootprintByReference(r).FindPadByNumber(i).GetNetname()for r,i in (p.split('.')for p in allpins)};h.export(str(Path(src).resolve()),out,nets=N,terminal_refs={p.split('.')[0]for p in allpins},all_occurrences=True);sys.exit()
import numpy as np,scipy.sparse as sp,scipy.sparse.linalg as spl,host_fem as h
D=json.load(gzip.open(src));area=float(sys.argv[4]);orig=h.triangle.triangulate;h.triangle.triangulate=lambda args,opts:orig(args,opts+'q8');nets={p:D['pins'][p][0] for p in allpins};os.environ['FEM_BARREL_MM']='.018';os.environ['FEM_SNAP_MM']='.0001';res={name:[] for name in cases}
for net in sorted(set(nets.values())):
 d={**D,'planes':{n:v for n,v in D['planes'].items() if n.split(':')[0]==net},'pins':{p:v for p,v in D['pins'].items() if v[0]==net},'vias':[v for v in D['vias'] if v[0]==net]};K,pin=h.assemble(d,area);K*=1000*.90/(.01724*(1+.00393*60));n=K.shape[0];root=np.arange(n);gr=collections.defaultdict(list)
 for p,i in pin.items():gr[p.split('@')[0]].append(i)
 for ids in gr.values():root[ids]=min(ids)
 ux,inv=np.unique(root,return_inverse=True);T=sp.coo_matrix((np.ones(n),(np.arange(n),inv)),shape=(n,len(ux))).tocsr();A=(T.T@K@T).tocsr();pp={q:inv[v]for q,v in pin.items()};_,lab=sp.csgraph.connected_components(A,directed=False);solvers={}
 for name,rr in cases.items():
  rows=[(a,b,i) for a,b,i in rr if nets[a]==net];assert all(nets[b]==net for a,b,i in rows)
  if not rows:continue
  ref=pp[rows[0][0]];mask=lab==lab[ref];I=np.zeros(len(ux));
  for a,b,i in rows:I[pp[a]]+=i;I[pp[b]]-=i
  assert np.all(mask[I!=0]);mask[ref]=False;V=np.zeros(len(ux));
  if ref not in solvers:solvers[ref]=spl.factorized(A[mask][:,mask].tocsc())
  V[mask]=solvers[ref](I[mask]);err=float(np.max(np.abs((A@V-I)[mask])));assert err<2e-5 and np.isfinite(V).all();res[name].append(dict(net=net,branches=rows,drop_mV=[round(1000*(V[pp[a]]-V[pp[b]]),5)for a,b,i in rows],foil_barrel_loss_W=float(I@V),residual_A=err));
 print(net,n,flush=True)
Path(out).write_text(json.dumps(dict(sha256=D['sha256'],mesh_max_area_mm2=area,barrel_wall_mm=.018,copper_C=80,nominal_foil_fraction=.90,modes=res),indent=1)+'\n')
