"""Copper-only local spreading sensitivity, not board-to-air Rtheta. Physical hot pad injection, six actual foils and 18um plated barrels. Compare identical 6mm isothermal radius boundary across boards."""
from pathlib import Path
import gzip,json,sys
R=Path.cwd();sys.path.insert(0,str(R/'manufacturing/size25/power'));mode,b,out=sys.argv[1:4];groups={'K301.common':['K301.11'],'K301.NC_RUN_12':['K301.12'],'K301.NO_CHARGE_14':['K301.14'],'Q201.tab':['Q201.2'],'U500.out':['U500.4'],'U12.in':['U12.2'],'U530.VBUS':['U530.2','U530.3'],'U22.VDD5':['U22.30'],'U508.ground':['U508.2']}
for ref in ('Q101','Q102','Q201','Q202','Q301'):
 for label,pin in [('drain',2),('source',3)]:groups[ref+'.'+label]=[f'{ref}.{pin}']
for ref in ('C510','C526','C560','C561','C562','C911','R921'):groups[ref+'.1']=[ref+'.1']
if mode=='export':
 import pcbnew as k,host_copper as hc
 br=k.LoadBoard(b);fps={f.GetReference():f for f in br.GetFootprints()};nets={fps[r].FindPadByNumber(i).GetNetname()for refs in groups.values() for r,i in (a.split('.')for a in refs)if r in fps};hc.export(b,out,nets=nets,terminal_refs={r.split('.')[0] for refs in groups.values()for r in refs},all_occurrences=True);sys.exit()
import numpy as np, scipy.sparse.linalg as sl,scipy.sparse.csgraph as cg, host_fem as h
d=json.load(gzip.open(b));orig=h.triangle.triangulate;cases={};area=float(sys.argv[4]);
for label,refpads in groups.items():
 pins={key:v for key,v in d['pins'].items() if key.split('@')[0] in refpads};
 if not pins:continue
 n,layer,center=next(iter(pins.values()));pts=[v[2] for v in pins.values()];sx,sy=np.min(pts,axis=0)-7;ex,ey=np.max(pts,axis=0)+7
 def tri(args,opts):
  t=orig(args,opts+'q8');nodes.extend(t['vertices']);return t
 h.triangle.triangulate=tri;nodes=[];d1={**d,'roi_mm':[sx,sy,ex,ey],'planes':{key:v for key,v in d['planes'].items()if key.split(':')[0]==n},'pins':pins,'vias':[row for row in d['vias']if row[0]==n]};K,p=h.assemble(d1,area);co=np.array(nodes);assert len(nodes)==K.shape[0];K*=.39*.9 # 390 W/m.K at nominal sheet * same 90% cross-section factor.
 src=np.zeros(K.shape[0],dtype=bool);src[list(p.values())]=True;sink=np.min([np.sqrt(((co-a)**2).sum(axis=1)) for a in pts],axis=0)>=6.;_,lab=cg.connected_components(K,directed=False);reachable=np.isin(lab,lab[src]);inside=reachable & ~src & ~sink;T=np.zeros(len(nodes));T[src]=1;T[inside]=sl.spsolve(K[inside][:,inside],(-K@T)[inside]);Q=K@T;g=Q[src].sum();cases[label]=dict(K_per_W=float(1/g) if g>1e-10 else None,source_nodes=len(p),temperature_residual_W=float(np.max(np.abs(Q[inside]))),nodes=len(T));print(label,cases[label],flush=True)
Path(out).write_text(json.dumps(dict(native=d['sha256'],fixed_radius_mm=6,Cu_W_mK=390,Cu_factor=.90,barrel_mm=.018,mesh_mm2=area,cases=cases,limits='1 K ideal common source at contacted mounted-face anchors (50 um electrode approximation); 0 K beyond 6 mm from nearest anchor, through-plane conduction only along registered same-net barrel sites. No solder, dielectric, other physical body, coefficient of convection, heat generation/thermal interactions or junction-to-air model.'),indent=2)+'\n')
