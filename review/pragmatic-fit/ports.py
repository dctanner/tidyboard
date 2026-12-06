"""Independent two-source MNA, six films' *native* sheet geometry. No uncut-control switch or dummy port. Run export then solve(s)."""
from pathlib import Path
import gzip,sys,math,json,itertools
D=Path(__file__).resolve().parent;R=D.parents[1];sys.path.insert(0,str(R/'manufacturing/size25/power'));bp=R/'hardware/pragmatic-fit/tidyboard.kicad_pcb';refs='J611 J530 U500 U635 U530 U22 U12 CN1 CN2 J102 J101 U11 J800 R921 U510 TP901 Q202 F500 R635 R636 C637 C638 C639 C640 C603 C531 C53 C530 R530'.split()
if sys.argv[1]=='export':
 import host_copper as h
 h.export(str(bp),sys.argv[2],nets=h.NETS|{'HOST5_REG','BUCK_VIN','P0_BULK'},terminal_refs=refs);quit()
import host_fem as h
import numpy as np,scipy.sparse as sp
from scipy.sparse.linalg import splu
src,out,area=sys.argv[2:5];d=json.load(gzip.open(src));orig=h.triangle.triangulate;h.triangle.triangulate=lambda i,o:orig(i,o+'q8');K,p=h.assemble(d,float(area));N=K.shape[0];aux=['P0+','P1+','P0-','P1-','CC0','CC1','CM+','CM-','HOSTOUT','HOSTG','HOSTIN'];ix={**p,**{n:N+i for i,n in enumerate(aux)}};n=N+len(aux);rows=[];openrows=[];rho=.01724*(1+.00393*60);e=.90
# Protected input up to 9.70 -> first require 9.70 at ALL three converter input pairs. F500 pad used here only to measure connectivity loss, not override the delivered-input hypothesis.
for orient in itertools.product(range(2),repeat=2):
 rr=[];cc=[];gg=[]
 def r(a,b,v):
  a,b=ix[a],ix[b];G=1/v;rr.extend([a,b,a,b]);cc.extend([a,b,b,a]);gg.extend([G,G,-G,-G])
 # Module package conductance unknown; conservative 1mOhm per power terminal, sense voltage at divider PGND. Both sources inject at real pins. PGND returns are NOT fixed at U500 ground!
 for pin in (8,9):r('U635.'+str(pin),'HOSTOUT',.001)
 for pin in (1,16):r('U635.'+str(pin),'HOSTIN',.001)
 for pin in (17,18,19,20):r('U635.'+str(pin),'HOSTG',.001)
 for ip,op in itertools.product((2,3),(14,15)):r('U530.'+str(ip),'U530.'+str(op),4*.055)
 r('U12.2','U12.5',.068);r('R530.1','R530.2',.101)
 for j,pr,c,pins,inp,ron,o in zip(('J530','J611'),('P0','P1'),('CC0','CC1'),(('U530.11','U530.13'),('U22.2','U22.1')),('U530.4','U22.30'),(.600,1.25),orient):
  for pad in ('A4','A9','B4','B9'):r(j+'.'+pad,pr+'+',.050)
  for pad in ('A1','A12','B1','B12'):r(j+'.'+pad,pr+'-',.050)
  r(inp,pins[o],ron);r(j+'.'+'AB'[o]+'5',c,.05)
 for pin,(net,_,_) in d['pins'].items():
  if pin.startswith(('CN1.','CN2.')) and net in ('+5V','GND'):r(pin,'CM+' if net=='+5V' else 'CM-',.09)
 A=sp.block_diag((K*(1000*e/rho),sp.csr_matrix((len(aux),len(aux)))),format='csr')+sp.coo_matrix((gg,(rr,cc)),shape=(n,n)).tocsr();fixed=[ix[i] for i in ('U500.3','U500.4','HOSTOUT','F500.2')];_,lab=sp.csgraph.connected_components(A,directed=False);connected=np.isin(lab,lab[fixed]);keep=connected.copy();keep[fixed]=False;lu=splu(A[keep][:,keep].tocsc())
 # Reciprocal transfer resistances: static contact and PCB multiport network referenced to U635 output and its own ground bank, not U500.3.
 pairs=[(r+'.1',r+'.2') for r in ('C637','C638','C639','C640','C530','C603','C531','C53')]+[('P0+','P0-'),('P1+','P1-'),('CC0','P0-'),('CC1','P1-'),('R635.1','R636.2')];Z=np.zeros((len(pairs),len(pairs)))
 for i,(a,b0) in enumerate(pairs):
  Q=np.zeros(n);Q[ix[a]]-=1;Q[ix[b0]]+=1;Q[ix['HOSTG']]-=1;V=np.zeros(n);V[keep]=lu.solve(Q[keep]);Z[:,i]=[V[ix[b]]-V[ix[a]]-V[ix['HOSTG']] for a,b in pairs]
 assert np.max(abs(Z-Z.T))<1e-7
 Path(out+'.z'+''.join(map(str,orient))).write_text(json.dumps(dict(pairs=pairs,Z=Z.tolist())))
 for mode,total,cm,vb,vc,other,motor,access in [('usb7',7,2.95,(1.5,1.5),(.25,.211),.100,(1.4,2),0),('mobile',4.5,2.95,(.40,.35),(0,0),.100,(2.5,3),0),('full',8.5,2.95,(1.5,1.5),(.25,.211),.100,(2,3),1),('5A-CM5-stress',8.5,5,(1.5,1.5),(.25,.20),.003,(2,3),0)]:
  for phase,m in [('no-assist',0),('steady',motor[0]),('brief',motor[1])]:
   I=np.zeros(n)
   def load(a,b,current):I[ix[a]]-=current;I[ix[b]]+=current
   hh=sum(vb)+sum(vc)+other;ccur=total-hh
   load('CM+','CM-',cm)
   for j in (0,1):load('P%d+'%j,'P%d-'%j,vb[j]);load('CC%d'%j,'P%d-'%j,vc[j])
   for a,b,v in [('U12.2','U12.3',.0003),('U12.5','U12.3',.0007),('U530.5','U530.21',.001),('U22.30','U22.31',other-.002)]:load(a,b,v)
   hdmi=.055 if mode in ('usb7','full') else 0
   load('U11.4','U11.2',hdmi)
   for pin in ('J101.1','J101.2'):load(pin,'J101.3',access/2)
   load('J102.1','J102.3',ccur-cm-hdmi-access);assert ccur-cm-hdmi-access>=0
   I[ix['HOSTG']]-=hh
   ih=5.50*hh/(9.70*.85);ic=5.25*ccur/(9.70*.85);load('HOSTIN','F500.2',ih);load('U500.2','F500.2',ic)
   if m:
    for start,end,v in [('J800.1','U510.9',m),('R921.2','U510.9',.045),('U510.9','Q202.3',(m+.045)*12.25/9.7/.85),('U500.3','Q202.3',ic),('HOSTG','Q202.3',ih),('TP901.1','Q202.3',.04)]:I[ix[start]]+=v;I[ix[end]]-=v
   assert np.all(connected[I!=0]);V=np.zeros(n);V[keep]=lu.solve(I[keep]);err=max(abs((A@V-I)[keep]));assert err<.000020,(err,mode);v=lambda a:V[ix[a]];hosttrough=5.15;hsrc=hosttrough+v('HOSTG');row=dict(mode=mode,phase=phase,orient=orient,CM5_V=4.96+v('CM+')-v('CM-'),HOST_source_V=hosttrough,KCL_A=err,host_A=hh,other5_A=ccur,VIN_U635_pos_drop=-v('HOSTIN'),VIN_U500_pos_drop=-v('U500.2'),host_ref_delta=v('R635.1')-v('R636.2')+v('HOSTG'),ground_difference_host_to_core=v('HOSTG'),GND_return_U635_vs_Q202=v('HOSTG')-v('Q202.3'),GND_return_U500_vs_Q202=-v('Q202.3'),GND_return_U510_vs_Q202=v('U510.9')-v('Q202.3'),GND_return_J800_vs_U510=v('J800.1')-v('U510.9'))
   for j in (0,1):row['J'+('530','611')[j]+'_V']=hsrc+v('P%d+'%j)-v('P%d-'%j);row['VCONN%d_V'%j]=hsrc+v('CC%d'%j)-v('P%d-'%j)
   # Equal per-contact R assumptions still produce unequal sharing from native copper. Record actual extrema; this is NOT an aged-contact bound, and does not qualify 4 mm module sockets.
   row['contact_abs_A']={f'{j}.{pin}':abs(v(f'{j}.{pin}')-v(f'P{idx}{side}'))/.05 for idx,j in enumerate(('J530','J611')) for side,pins in [('+',('A4','A9','B4','B9')),('-',('A1','A12','B1','B12'))] for pin in pins}
   row['CM5_positive_abs_A']={f'CN1.{num}':abs(v(f'CN1.{num}')-v('CM+'))/.09 for num in range(57,63)};assert abs(sum(row['CM5_positive_abs_A'].values())-cm)<.0001
   rows.append(row)
 # Maximum, not minimum: attached/permission-on sockets may draw zero. Give neither port credit for its rated-current drop. Hold the *actual FB divider* pair at the upper allocation; explore all core/motor ground offsets. Disconnected ports must instead turn off/discharge (dynamic state-machine qualification separate).
 hi=1.015*(1+4.3*(1+.0025)/(1-.0025))
 for idle in ('both','J530','J611'):
  vb0,vb1=(0 if idle in ('both','J530') else 1.5),(0 if idle in ('both','J611') else 1.5);vc0,vc1=.25*bool(vb0),.211*bool(vb1)
  for vin,core,m,bias in itertools.product((9.70,12.66),(.0,3.439),(0.,1.4,2.,3.),(.0,.10)):
   I=np.zeros(n);hh=vb0+vb1+vc0+vc1+bias
   for pnum,l,c in ((0,vb0,vc0),(1,vb1,vc1)):load(f'P{pnum}+',f'P{pnum}-',l);load(f'CC{pnum}',f'P{pnum}-',c)
   load('U22.30','U22.31',bias);I[ix['HOSTG']]-=hh
   for a,b_,u in [('CM+','CM-',2.95),('J102.1','J102.3',.434),('U11.4','U11.2',.055)]:load(a,b_,u*bool(core))
   ih=5.50*hh/(vin*.85);ic=5.25*core/(vin*.85);load('HOSTIN','F500.2',ih);load('U500.2','F500.2',ic)
   for a,b_,u in [('J800.1','U510.9',m),('R921.2','U510.9',.045*bool(m)),('U510.9','Q202.3',(m+.045*bool(m))*12.25/vin/.85),('U500.3','Q202.3',ic),('HOSTG','Q202.3',ih),('TP901.1','Q202.3',.04)]:I[ix[a]]+=u;I[ix[b_]]-=u
   assert np.all(connected[I!=0]);V=np.zeros(n);V[keep]=lu.solve(I[keep]);err=max(abs((A@V-I)[keep]));assert err<.000020
   src=hi-v('R635.1')+v('R636.2');openrows.append(dict(idle=idle,orientation=orient,Vin=vin,core_A=core,motor_A=m,bias_A=bias,VFB_pair_V=hi,J530_V=src+v('P0+')-v('P0-'),J611_V=src+v('P1+')-v('P1-'),residual_A=err))
 print('orientation',orient,'done',flush=True)
Path(out+'.idle').write_text(json.dumps(dict(board_sha256=d['sha256'],mesh_area=float(area),rows=openrows),separators=(',',':'))+'\n');Path(out).write_text(json.dumps(dict(board_sha256=d['sha256'],mesh_area=float(area),rows=rows),indent=1)+'\n')
