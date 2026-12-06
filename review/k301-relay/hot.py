"""Same electrode/sheet solver as joined_power; ONLY the 3 dedicated relay legs, no component or harness losses."""
import pathlib,sys,gzip,json,collections,os
p=pathlib.Path(__file__).resolve().parents[2];sys.path.insert(0,str(p/'hardware/tidyboard/tools'));sys.path.insert(0,str(p/'manufacturing/size25/power'));mode,src,out=sys.argv[1:4]
if mode=='export':
 import host_copper as c
 c.export(src,out,nets={'/battery/HARNESS_FUSED_POS','/battery/RUN','/battery/CHARGE_BAT'},terminal_refs={'K301','J201','Q301','R116'},all_occurrences=True);quit()
import host_fem as h,numpy as np,scipy.sparse as sp,scipy.sparse.linalg as sl
m=float(sys.argv[4]);d=json.load(gzip.open(src));old='K301.11' in d['pins']; orig=h.triangle.triangulate;h.triangle.triangulate=lambda a,o:orig(a,o+'q8'); res=[]
for a,z,curr in [('J201.2','K301.11' if old else 'K301.4',[9.,11.,-2.4]),('K301.12' if old else 'K301.3','Q301.3',[9.,11.]),('R116.2','K301.14' if old else 'K301.5',[2.4])]:
 n=d['pins'][a][0];assert n==d['pins'][z][0];one={**d,'planes':{q:g for q,g in d['planes'].items() if q.split(':')[0]==n},'pins':{p:s for p,s in d['pins'].items() if s[0]==n},'vias':[v for v in d['vias'] if v[0]==n]};K,pins=h.assemble(one,m);K*=1000*.9/(.01724*(1+.00393*60));sz=K.shape[0];root=np.arange(sz);gr=collections.defaultdict(set)
 for p0,ix in pins.items():gr[p0.split('@')[0]].add(ix)
 for ix in gr.values():root[list(ix)]=min(ix)
 ux,ci=np.unique(root,return_inverse=True);T=sp.coo_matrix((np.ones(sz),(np.arange(sz),ci)),shape=(sz,len(ux))).tocsr();A=(T.T@K@T).tocsr();ia,ib=ci[pins[a]],ci[pins[z]];_,lab=sp.csgraph.connected_components(A,directed=False);assert lab[ia]==lab[ib];mask=lab==lab[ia];mask[ib]=False;v=np.zeros(len(ux));i=np.zeros(len(ux));i[ia]=1.;i[ib]=-1.;v[mask]=sl.spsolve(A[mask][:,mask],i[mask]);err=np.max(abs((A@v-i)[mask]));assert np.isfinite(err) and err<.000001;r=v[ia]-v[ib];res.append(dict(net=n,ends=[a,z],unit_residual_A=err,nodes=sz,hot_mOhm=r*1000,stress=[dict(current_A=t,drop_mV=1000*r*t,sheet_W=t*t*r) for t in curr]))
pathlib.Path(out).write_text(json.dumps(dict(board=d['sha256'],mesh_triangle_area_mm2=m,barrel_mm=os.environ['FEM_BARREL_MM'],copper_C=80,foil_factor=.90,legs=res),indent=1)+'\n')
