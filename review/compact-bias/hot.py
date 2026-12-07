"""Native planar copper + through barrels. Board-specific remote sense; never remap prior U500 pins."""
from pathlib import Path
import os,sys,json,gzip,itertools,collections,math
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'manufacturing/size25/power'));mode,src,out=sys.argv[1:4];refs=set('U500 U530 U12 U22 J530 J611 CN1 CN2 J102 J101 U11 C603 U508 C509 R500 R508 R509 R921 U510 Q202 J800 TP901 F500'.split())
if mode=='export':
 import host_copper as hc
 from sense import fb_path
 hc.export(src,out,nets=hc.NETS|{'CC_BIAS'},terminal_refs=refs);d=json.load(gzip.open(out));d['fb_upper_ohm']=fb_path(src);gzip.open(out,'wb').write(json.dumps(d).encode());sys.exit()
import host_fem as h,numpy as np,scipy.sparse as sp,scipy.sparse.linalg as spl
area=float(sys.argv[4]);d=json.load(gzip.open(src));orig=h.triangle.triangulate;h.triangle.triangulate=lambda inp,opts:orig(inp,opts+'q8');K,p=h.assemble(d,area);K*=1000*.9/(.01724*(1+.00393*60));N=K.shape[0];ids={**p,**{r:N+i for i,r in enumerate(['J0+','J1+','J0-','J1-','C0','C1','CM+','CM-'])}};base=True;assert all(d['pins'][p][0]=='CC_BIAS' for p in ('U22.30','U530.4','U508.7')) and all(d['pins'][p][0]=='+5V' for p in ('U530.2','U12.2','U500.4'));assert base==('U500.24' not in p), 'unrecognized native module topology';fixed=[ids[n] for n in (['U500.3','U500.4'] if base else ['U500.'+str(i) for i in [1,20,8,9,12,13,21,22,24,25]])];rows=[];boost='U508.7' in p
for flips in itertools.product(range(2),repeat=2):
 cov=[]
 def resistor(a,b,r):cov.append((ids[a],ids[b],r,a,b))
 if boost:resistor('U508.7','U508.2',.000001) # incremental ideal regulated voltage relation at its own local ground
 for a,b in itertools.product([2,3],[14,15]):resistor(f'U530.{a}',f'U530.{b}',.055*4)
 resistor('U12.2','U12.5',.068)
 for j,(port,u,ccpins,ron) in enumerate([('J530','U530.4',['U530.11','U530.13'],.6),('J611','U22.30',['U22.2','U22.1'],1.25)]):
  for q in ['A4','A9','B4','B9']:resistor(port+'.'+q,'J'+str(j)+'+',.050)
  for q in ['A1','A12','B1','B12']:resistor(port+'.'+q,'J'+str(j)+'-',.050)
  resistor(u,ccpins[flips[j]],ron);resistor(port+'.'+'AB'[flips[j]]+'5','C'+str(j),.05)
 for key,(n,l,pt) in d['pins'].items():
  if key.startswith(('CN1.','CN2.')) and n in ('+5V','GND'):resistor(key,'CM+' if n=='+5V' else 'CM-',.09)
 rr=[];cc=[];vv=[]
 for a,b,r,_,_ in cov:rr.extend([a,b,a,b]);cc.extend([a,b,b,a]);vv.extend([1/r,1/r,-1/r,-1/r]);
 A=sp.block_diag((K,sp.csr_matrix((8,8))),format='csr')+sp.coo_matrix((vv,(rr,cc)),shape=(N+8,N+8)).tocsr();_,lab=sp.csgraph.connected_components(A,directed=False);keep=np.isin(lab,lab[fixed]);keep[fixed]=False;lu=spl.factorized(A[keep][:,keep].tocsc())
 for kind,rturn,cm,cc1,usb in itertools.product(['host','run','pulse'],[0],[0.0,2.95,5.0],[.20,.211,.25],[0,1]):
  bI=np.zeros(N+8)
  def pair(a,b,i):bI[ids[a]]-=i;bI[ids[b]]+=i
  pair('CM+','CM-',cm); pair('U12.5','U12.3',.0007);pair('U12.2','U12.3',.0003);pair('U530.5','U530.21',.001);pair('U22.30','U22.31',.001);pair('R508.1','R509.2',.00052);pair('U530.4','U530.21',.00035) # divider+strap allowance and IN2 bias; do not assume zero accessory consumption
  for j,ic in enumerate([.25,cc1]):pair('J'+str(j)+'+','J'+str(j)+'-',1.50*usb);pair('C'+str(j),'J'+str(j)+'-',ic*usb)
  if cm==2.95:
   for a in ['J101.1','J101.2']:pair(a,'J101.3',.50)
   pair('U11.4','U11.2',.055);pair('U22.30','U22.31',.097);fan=.945-(cc1-.2)*usb
  else:fan=.047-(cc1-.2)*usb
  # For simultaneous 2x.25 +5A CM5 keep even the 47mA accessory, label 8.55A as stress.
  if cm==5:fan=.047
  if cm==0:fan=0
  aux=(.00187+(.097 if cm==2.95 else 0)+(.25+cc1)*usb) if boost else 0;auxin=aux*5.50/(4.75*.85)
  if boost and cm==2.95:fan-=auxin-aux+.00087 # only the extra stress ballast, never the 350mA cooler or any entitlements
  pair('J102.1','J102.3',fan);i5=cm+3*usb+(.25+cc1)*usb+.00387+fan+(1+.055+.097 if cm==2.95 else 0)+auxin-aux
  if boost:pair('U508.1','U508.2',auxin)
  if kind!='host':
   mot=2 if kind=='run' else 3;pair('U510.9','J800.1',mot);pair('U510.9','R921.2',.045);pair('Q202.3','U510.9',12.25*(mot+.045)/(.85*9.7));pair('Q202.3','U500.3' if base else 'U500.24',5.25*i5/(.85*9.7));pair('Q202.3','TP901.1',.020)
  assert all(keep[i] or i in fixed for i in np.flatnonzero(bI));v=np.zeros(N+8);v[keep]=lu(bI[keep]);kcl=max(abs((A@v-bI)[keep]));assert kcl<2e-5
  g=lambda k:v[ids[k]];adjust=0 if base else g('R507.1')-g('R506.1');source=(4.96 if base else ((5.0666667 if boost else 5.065)*.99-.011))+adjust;hi=(5.23 if base else (5.0666667 if boost else 5.065)*1.01+.011)+adjust
  vs=lambda a,b:round(source+g(a)-g(b),7);pairs={ab:vs(x,y) for ab,x,y in [('j530','J0+','J0-'),('j611','J1+','J1-'),('cc530','C0','J0-'),('cc611','C1','J1-'),('cm5','CM+','CM-')]}
  # TI SLVSHL0F p7 §5.6 prints MIN 4.2 and MAX 0.2% FPWM external divider. Treat 4.2% as adverse negative deviation from VOUT_SET per footnote, not additional to reference offset contained in this end-to-end row. Neither characterized row is a guarantee at actual VIN/VOUT. Use wider of §5.5 and §5.6 at each end, plus independent external errors and ripple.
  rtlo=14300*(1-.0005)*(1-.001);rthi=14300*(1+.0005)*(1+.001);rblo=1800*(1-.0002)*(1-.0005);rbhi=1800*(1+.0002)*(1+.0005);lo=min(.591,.6*(1-.042))*(1+rtlo/rbhi)-30e-9*rthi-.025;hi_cc=max(.609,.6*(1+.002))*(1+rthi/rblo)+30e-9*rthi+.025
  for j,key in enumerate(('cc530','cc611')):pairs[key]=round(lo+g('C'+str(j))-g('J'+str(j)+'-'),7)
  # Upper and lower sense land voltages are NOT ideal local output and ground. The lower-reference error appears multiplied by Rtop/Rbottom at VOUT. Bound either sign plus the drop along the entire FB net (see sense.py).
  gain=rthi/rblo; top_diff=g('U508.7')-g('R508.1'); ground_diff=g('R509.2')-g('U508.2'); fb_allow=(1+gain)*.00052*d['fb_upper_ohm']; extra=abs(top_diff)+gain*abs(ground_diff)+fb_allow
  for key in ('cc530','cc611'):pairs[key]-=extra
  cur=[(a,b,(g(a)-g(b))/r) for _,_,r,a,b in cov];totloss=sum(i*i*r for (_,_,r,_,_),(_,_,i) in zip(cov,cur));pall=v@bI;rows.append(dict(mode=kind,flips=flips,CM5_A=cm,VCONN1_A=cc1,loaded=usb,rail_A=round(i5,4),boost_output_A=aux,boost_input_A=auxin,local_source_lo=source,local_source_hi=hi,boost_source_lo=lo-extra,boost_source_hi=hi_cc+extra,feedback_bounds_V={'Vout_minus_upper':top_diff,'lower_minus_GND':ground_diff,'FB_copper_allow':fb_allow,'total_abs':extra},trim_ground_delta_V=g('R500.2')-g('U500.3'),aux_terminal_range_V={n:[lo-extra+g(t)-g(u),hi_cc+extra+g(t)-g(u)] for n,t,u in [('U530.IN2','U530.4','U530.21'),('U22.VDD5','U22.30','U22.31')]},main_terminal_range_V={n:[source+g(t)-g(u),hi+g(t)-g(u)] for n,t,u in [('U530.IN1','U530.2','U530.21'),('U12.IN','U12.2','U12.3'),('U508.VIN','U508.1','U508.2')]}, boost_input_terminal_lo=vs('U508.1','U508.2'),boost_input_terminal_hi=round(hi+g('U508.1')-g('U508.2'),7),sense_correction=adjust,contact_volts_lo=pairs,contact_volts_hi={n:round(z+hi_cc-lo+2*extra,7) if n in ('cc530','cc611') else round(z+hi-source,7)for n,z in pairs.items()},plug_contact_max_A=max(abs(i)for a,b,i in cur if a.startswith(('J611','J530'))),cm5_max_positive_A=max(abs(i)for a,b,i in cur if b=='CM+'),copper_W=pall-totloss,switch_contact_W=totloss,kcl_A=kcl))
Path(out).write_text(json.dumps(dict(native_sha256=d['sha256'],area_mm2=area,barrel_mm=.018,Cu_C=80,min_foil=.9,rows=rows),indent=1)+'\n')
