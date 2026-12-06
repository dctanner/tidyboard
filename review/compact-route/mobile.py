"""Identical 7 A-study host/CM5 load points for four legacy connector orientations,
with both branches' native hot GND return currents superposed. No monitor/shunt,
ideal zero-drop source substitution or package swap on these incumbent-only boards.
"""
from pathlib import Path
import sys,collections,gzip,json,itertools,os
import numpy as np, scipy.sparse as sp,scipy.sparse.linalg as spl
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'manufacturing/size25/power'));import host_fem as h
D=json.load(gzip.open(sys.argv[1]));P=sys.argv[2];os.environ['FEM_BARREL_MM']='.018';os.environ['FEM_SNAP_MM']='.0001';original=h.triangle.triangulate;h.triangle.triangulate=lambda a,opts:original(a,opts+'q8');K,p=h.assemble(D,.075);K*=1000*.90/(.01724*(1+.00393*60));n=K.shape[0];ports=['J0+','J1+','J0-','J1-','CC0','CC1','CM+','CM-'];ii=p|{k:n+i for i,k in enumerate(ports)};rows=[]
for o in itertools.product(range(2),repeat=2):
 ar=[];ac=[];av=[]
 def r(a,b,r):
  i,j=ii[a],ii[b];ar.extend([i,j,i,j]);ac.extend([i,j,j,i]);av.extend([1/r,1/r,-1/r,-1/r])
 for a,b in itertools.product([2,3],[14,15]):r(f'U530.{a}',f'U530.{b}',.055*4)
 r('U12.2','U12.5',.068)
 for j,(port,u,cc,sw) in enumerate([('J530','U530.4',['U530.11','U530.13'],.6),('J611','U22.30',['U22.2','U22.1'],1.25)]):
  for pin in ('A4','A9','B4','B9'):r(f'{port}.{pin}',f'J{j}+',.05)
  for pin in ('A1','A12','B1','B12'):r(f'{port}.{pin}',f'J{j}-',.05)
  r(u,cc[o[j]],sw);r(f"{port}.{'AB'[o[j]]}5",f'CC{j}',.05)
 for p,(net,_,_) in D['pins'].items():
  if p.startswith(('CN1.','CN2.')) and net in ('GND','+5V'):r(p,'CM-' if net=='GND' else 'CM+',.09)
 A=sp.block_diag((K,sp.csr_matrix((8,8))),format='csr')+sp.coo_matrix((av,(ar,ac)),shape=(n+8,n+8)).tocsr();fixed=[ii['U500.3'],ii['U500.4']];_,lab=sp.csgraph.connected_components(A,directed=False);keep=np.isin(lab,lab[fixed]);keep[fixed]=False;lu=spl.factorized(A[keep][:,keep].tocsc())
 for name,i5,motor in [('mobile_steady',4.5,2.50),('mobile_1s',4.5,3),('usb_priority_steady',7,1.40),('usb_priority_1s',7,2)]:
  I=np.zeros(n+8)
  def draw(a,b,i):I[ii[a]]-=i;I[ii[b]]+=i
  draw('CM+','CM-',2.95);draw('U12.5','U12.3',.0007);draw('U12.2','U12.3',.0003);draw('U530.5','U530.21',.001);draw('U22.30','U22.31',.098)
  for j in range(2):draw(f'J{j}+',f'J{j}-',(.40,.35)[j] if i5==4.5 else 1.50);draw(f'CC{j}',f'J{j}-',0 if i5==4.5 else (.25,.20)[j]);
  if i5==7:draw('U11.4','U11.2',.055)
  draw('J102.1','J102.3',i5+I[I<0].sum());assert abs(-I[I<0].sum()-i5)<1e-9
  five=i5*5.25/(.85*9.7);v12=(motor+.045)*12.25/(.85*9.7)
  for end,start,amp in [('J800.1','U510.9',motor),('R921.2','U510.9',.045),('U510.9','Q202.3',v12),('U500.3','Q202.3',five),('TP901.1','Q202.3',.020)]:draw(start,end,amp)
  assert all(keep[i] or i in fixed for i in np.flatnonzero(I));v=np.zeros(n+8);v[keep]=lu(I[keep]);err=max(abs((A@v-I)[keep]));assert err<2e-5;V=lambda a,b:round(4.96+v[ii[a]]-v[ii[b]],7);rows.append(dict(case=name,rail5_A=i5,motor_A=motor,pack_A=five+v12+.020,orient=o,J530_V=V('J0+','J0-'),J611_V=V('J1+','J1-'),CM5_V=V('CM+','CM-'),VCONN0_V=V('CC0','J0-'),VCONN1_V=V('CC1','J1-'),VCONN_loads_A=[0,0] if i5==4.5 else [.25,.2],residual_A=err))
Path(P).write_text(json.dumps(dict(board_sha256=D['sha256'],mesh_mm2=.075,rows=rows),indent=2)+'\n')
