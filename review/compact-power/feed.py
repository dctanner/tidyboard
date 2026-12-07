"""Whole-board saved copper finite-element screen for governing steady run, 1 s pulse, and separate 3 A adapter/2.4 A charge mode. Distinct RAW_NEG, SHUNT_LOW and FET_D; no shortcuts through a shunt/FET. Sources are explicit numbered physical lands, and duplicate PTH tabs with one pin number are joined by an ideal component electrode. Non-copper losses are NOT counted. Not an ampacity, junction temperature, contact or protection qualification."""
import sys,os,json,gzip,collections,math,hashlib,itertools
from pathlib import Path
root=Path(__file__).resolve().parents[2];sys.path[:0]=[str(root/'manufacturing/size25/power'),str(root/'hardware/guard/tools')];import pack_contract as pc
mode,src,out=sys.argv[1:4];pairs={};branch5=pc.branch5();cx=pc.evaluate();cases={}
for case,i5,motor in [('run_steady',pc.I5,pc.IMOTOR),('run_1s',pc.I5,pc.IPULSE),('mobile_steady',4.5,2.5),('mobile_1s',4.5,3),('usb_priority_steady',7,1.4),('usb_priority_1s',7,2)]:
 branch5=pc.V5*i5/(pc.VIN*pc.ETA); v=pc.branch12(motor);pack=branch5+v+pc.BIAS; servo=motor+pc.BLEED
 pairs=[('J201.2','F201.1',pack),('F201.2','K301.11',pack),('K301.12','Q301.3',pack),('Q301.2','Q900.3',pack),('Q900.2','F500.1',branch5),('F500.2','U500.2',branch5),('Q900.2','U510.7',v),('Q900.2','TP902.1',pc.BIAS),('U510.11','R510.1',servo),('R510.2','U905.5',servo),('U905.6','J800.2',motor),('U905.6','R921.1',pc.BLEED),('J800.1','U510.9',motor),('R921.2','U510.9',pc.BLEED),('U510.9','Q202.3',v),('U500.3','Q202.3',branch5),('TP901.1','Q202.3',pc.BIAS),('Q202.2','Q201.2',pack),('Q201.3','R201.2',pack),('R201.1','J201.1',pack)];cases[case]=pairs
cases['charge_only']=[('J401.1','Q101.2',3),('Q101.3','Q102.3',3),('Q102.2','R105.1',3),('R105.2','U101.2',1.5),('R105.2','U101.3',1.5),('U101.24','L101.1',1.2),('U101.1','L101.1',1.2),('L101.2','R116.1',2.4),('R116.2','K301.14',2.4),('K301.11','F201.2',2.4),('F201.1','J201.2',2.4),('J201.1','R201.1',2.4),('R201.2','Q201.3',2.4),('Q201.2','Q202.2',2.4),('Q202.3','U101.25',2.4),('U101.25','J401.2',3.)]
sys.path.append(str(root/'manufacturing/size25'));from population import board_sha,HARNESS
rev=board_sha(src) if mode=='export' else json.load(gzip.open(src))['sha256']
target='a030a796d22d725a753e8d736835364ce33e733934027571928822a8cbc4aacd'
if '--compact-hybrid' in sys.argv:
 candidate=root/'hardware/compact-hybrid/tidyboard.kicad_pcb';target=hashlib.sha256(candidate.read_bytes()).hexdigest();assert rev==target
 if mode=='export':
  import pcbnew as k
  br=k.LoadBoard(str(candidate));uu=br.FindFootprintByReference('U500');assert uu.GetValue()=='TPSM843A22RDGR' and all(uu.FindPadByNumber(str(i)).GetNetname()=='BUCK_VIN' for i in (6,7,14,15,23)) and all(uu.FindPadByNumber(str(i)).GetNetname()=='GND' for i in (8,9,12,13,21,22,24,25));assert br.FindFootprintByReference('F201') is None and br.FindFootprintByReference('U508').FindPadByNumber('7').GetNetname()=='SS_CABLE_SUPPLY'
layout_controls=(HARNESS,'495d08ae8bc5ee858ee6e3cd4400dd5c9974f6f3f950bbb17d2bfcf2b38d9c0d','c7f997439d211895c951c0568baea274f044a4441b1b1dd4c730e4e3a6bd425c')
assert rev in (*layout_controls,target)
if rev in (*layout_controls,target):
 for name,rows in cases.items():
  links=[i for i,(a,e,_) in enumerate(rows) if a.startswith('F201.') or e.startswith('F201.')];i,j=links
  assert j==i+1 and rows[i][2]==rows[j][2] and {rows[i][0],rows[j][1]}=={'K301.11','J201.2'}
  cases[name]=rows[:i]+[(rows[i][0],rows[j][1],rows[i][2])]+rows[j+1:]
if rev==target:
 for name,rows in list(cases.items()):
  outrows=[]
  for a,e,i in rows:
   if e=='U500.2':outrows.extend((a,'U500.'+str(j),i/5)for j in (6,7,14,15,23))
   elif a=='U500.3':outrows.extend(('U500.'+str(j),e,i/8)for j in (8,9,12,13,21,22,24,25))
   else:outrows.append((a,e,i))
  cases[name]=outrows
allpins=set(q for rows in cases.values() for a,e,i in rows for q in (a,e));refs={q.split('.')[0] for q in allpins}
if mode=='export':
 import pcbnew as k,host_copper as hc
 b=k.LoadBoard(src);fs={f.GetReference():f for f in b.GetFootprints()};N={fs[r].FindPadByNumber(i).GetNetname() for r,i in (p.split('.') for p in allpins)};hc.export(src,out,nets=N,terminal_refs=refs,all_occurrences=True);sys.exit()
import numpy as np,shapely as s,scipy.sparse as sp,scipy.sparse.linalg as spl
import host_fem as h
area=float(sys.argv[4]);d=json.load(gzip.open(src));orig=h.triangle.triangulate;h.triangle.triangulate=lambda args,opts:orig(args,opts+'q8');nets={p:d['pins'][p][0] for p in allpins};data={'board_sha256':d['sha256'],'area_mm2':area,'stack':d['stack'],'roi_mm':d['roi_mm'],'barrel_mm':float(os.environ.get('FEM_BARREL_MM','.018')),'model':'80 C, 90% finished sheet thickness, barrel copper as explicit model parameter; package pins ideal except FETs/fuse/contact/cable/converter losses ALL excluded. Source/sink excitation stress in separate run and charge modes; host/fan output return distribution separately solved by host model, not superposed on these GND voltages. No signoff. Numeric residual must pass 20uA.','governing_contract':cx,'case':{c:[] for c in cases},'nodes_by_net':{}}
for n in sorted(set(nets.values())):
 d1={**d,'planes':{q:v for q,v in d['planes'].items() if q.split(':')[0]==n},'pins':{p:v for p,v in d['pins'].items() if v[0]==n},'vias':[v for v in d['vias'] if v[0]==n]};K,p=h.assemble(d1,area);K*=1000*.90/(.01724*(1+.00393*60));size=K.shape[0];root=np.arange(size);assert all(p0 in p for p0 in allpins if nets[p0]==n);gr=collections.defaultdict(set)
 for key,ix in p.items():gr[key.split('@')[0]].add(ix)
 for ids in gr.values():
  if len(ids)>1:root[list(ids)]=min(ids)
 ux,ci=np.unique(root,return_inverse=True);T=sp.coo_matrix((np.ones(size),(np.arange(size),ci)),shape=(size,len(ux))).tocsr();A=(T.T@K@T).tocsr();p={q:ci[v] for q,v in p.items()};data['nodes_by_net'][n]=size;_,labels=sp.csgraph.connected_components(A,directed=False)
 for name,rows in cases.items():
  rr=[(a,e,i) for a,e,i in rows if nets[a]==n];assert all(nets[e]==n for a,e,i in rr)
  if not rr:continue
  fixed=p[rr[0][0]];mask=labels==labels[fixed];I=np.zeros(len(ux));
  for a,e,current in rr:I[p[a]]+=current;I[p[e]]-=current
  row={'net':n,'branches':[list(z) for z in rr]}
  try:
   assert np.all(mask[I!=0]),'electrode unconnected';mask[fixed]=False;V=np.zeros(len(ux));V[mask]=spl.spsolve(A[mask][:,mask],I[mask]);res=np.max(abs((A@V-I)[mask]));assert np.all(np.isfinite(V)) and res<.00002,('numeric residual A',float(res));row.update(max_residual_A=res,sheet_loss_W=float(V@I),actual_drop_mV=[round(1000*(V[p[a]]-V[p[e]]),4) for a,e,i in rr]);
  except Exception as x:row['refusal']=repr(x)
  data['case'][name].append(row)
 print(n,size,flush=True)
Path(out).write_text(json.dumps(data,indent=1)+'\n')
