"""Engineering estimate, not a production guaranteed transient. Transcribe typical EVM open-loop complex response and close it over *this native's* reciprocal multiport network. EVM/DC comparator and explicit stress variations; no fictitious guaranteed controller delay."""
import numpy as np,json,sys,math,itertools,hashlib
from pathlib import Path
src=Path(sys.argv[1]);out=Path(sys.argv[2]);N=8192;dt=.25e-6;t=np.arange(N)*dt;f=np.fft.rfftfreq(N,dt);s=2j*np.pi*f;s[0]=1e-9j
# TI SLVUC93 §5.3 Fig5-11: 12 V, 5 V / 6 A, 1 MHz, 110uF effective, 22pF CFF. Manually sampled from 1.1kHz..320kHz. Phase margin ordinate is loop phase plus 180. Above the measured range force rolloff; do not interpret as switching or ESL characterization.
fk=np.array([30,100,500,1100,1300,1500,2000,2500,3200,4000,5000,6300,8000,1e4,13e3,16e3,20e3,25e3,32e3,40e3,50e3,63e3,80e3,100e3,130e3,160e3,200e3,250e3,280e3,320e3,500e3,1e6,2e6]);db=[84,75,59,51,49.6,46.5,40.7,35.7,31.4,27.9,23.6,19.8,15.9,12.8,9.3,7,4.7,2.3,0,-1.9,-4.3,-6.2,-8.5,-10.1,-12.4,-14.3,-16.7,-19,-20.5,-23.3,-35,-55,-80];pm=[90,90,100,110,85,66,45,38,35,31,35,38,42,45,52,56,59,63,65,68,68,66,64,61,54,45,30,14,-2,-40,-80,-140,-180];logf=np.log10(np.maximum(f,30));T=10**(np.interp(logf,np.log10(fk),db)/20)*np.exp(1j*np.deg2rad(np.interp(logf,np.log10(fk),pm)-180));ramp=lambda x:np.clip(x,0,1)
def pulse(rise,dur,fall):return ramp((t-.00025)/rise)-ramp((t-.00025-dur)/fall)
# Correlated step, not a single 10mA digital fixture. Conservative rectangular fault/dual attach supply demand stays at max current limit for >=500us; no promise 4.75 at an intentionally shorted or still-ramping output. Check *regulated feeder* at attach, each VALID contact in operation.
profiles={'both-loaded':([0,0,0,0],[1.5,1.5,.25,.211],pulse(1.5e-6,.0007,1.5e-6)),'both-attach-limit':([0,0,0,0],[1.82,2.50,.410,.375],pulse(4e-6,.0007,4e-6)),'J530-retained':([1.5,0,.25,0],[0,2.50,0,.375],pulse(4e-6,.0007,4e-6)),'J611-retained':([0,1.5,0,.211],[1.82,0,.410,0],pulse(4e-6,.0007,4e-6))} ; names=['J530','J611','VC0','VC1','VFB','BUCK']
# Divider tempco 10ppm/K per resistor, temp excursion 100K. Add 0.10% per leg life allocation. Include 1.5% combined ref/line/load/ripple/DC sense error beyond ratio; a design gate, not IC guarantee under every condition.
ratio=43e3/10e3;tol=.0005+.001+.001;lo=.985*(1+ratio*(1-tol)/(1+tol));hi=1.015*(1+ratio*(1+tol)/(1-tol));rows=[]
for ori in ('00','01','10','11'):
 q=json.loads(Path(str(src)+'.z'+ori).read_text());Z=np.array(q['Z']);Nport=len(Z);ncap=8; assert Nport==13
 for cf,ef,gain,delay,yload,cff in itertools.product((.64,1.32),(.65,2),(.70,1.30),(0,.45e-6),(0,1.2),(.95e-9,1.05e-9)):
  # Both operating and aging allowances rather than nominal-only. Sweep modulator effective gm, 0..1.2 S EVM incremental test-load admittance, ± added loop phase/timing, MLCC bias, electrolytic ESR and mounting inductance. Bounds are sensitivities, not data-sheet limits on loop shape.
  corner=[cf,ef,gain,delay,yload,cff];C=1e-6*np.array([27.5,27.5,220,220,220,48,5,220])*cf;esr=np.array([.002,.002,.006,.006,.040,.003,.005,.040])*ef;L=np.array([1,1,4,4,15,10,10,15])*1e-9
  for load,(base,amps,wave) in profiles.items():
   y=np.zeros((len(s),Nport),complex);y[:,:ncap]=1/(1/(s[:,None]*C)+esr+s[:,None]*L); y[0,:]=0
   if load in ('both-attach-limit','J530-retained'):y[:,7]=0 # C53 is being charged, cannot simultaneously support feeder; included via draw below.
   # No port output credited for synchronous droop recovery while in current limit. VCONN cable caps part of its bounded current, do not add phantom available hold-up.
   M=np.eye(Nport)+Z[None,:,:]*y[:,None,:];u=np.linalg.solve(M,np.ones((len(s),Nport,1)))[:,:,0];demand=np.r_[np.zeros(ncap),amps,0];v0=np.linalg.solve(M,np.broadcast_to((Z@demand)[None,:,None],(len(s),Nport,1)))[:,:,0];yt=np.sum(y*u,axis=1);yi=np.sum(y*v0,axis=1);g=T*(s*110e-6/(1+s*110e-6*.002)+yload)*gain*np.exp(-s*delay);g[0]=1e12
   # KCL: controlled current source injects -g*Vfb into host plane, whose distributed ports accept sum(yv+I). The candidate's 1nF across 43.0k increases phase lead at the lower crossover of its much larger output filter; EVM retains 22pF across 40.2k. Check the differential loop modification explicitly.
   def beta(rt,c):return (1+s*c*rt)/(1+rt/1e4+s*c*rt)
   g*=beta(43e3,cff)/beta(40.2e3,22e-12)
   vsrc=(yi-sum(amps)+g*v0[:,-1])/(yt+g*u[:,-1]);v=u*vsrc[:,None]-v0;v=np.concatenate([v,vsrc[:,None]],axis=1);waveform=np.fft.irfft(v*np.fft.rfft(wave)[:,None],n=N,axis=0)
   ol=g*u[:,-1]/(yt+1e-20);cross=np.where((abs(ol[:-1])>=1)&(abs(ol[1:])<1))[0];ii=int(cross[-1]);degrees=np.angle(ol[ii],deg=True);margin=180+degrees if degrees<0 else degrees-180
   # midline is no-load. Model includes full mated native interconnect & switch DC drops for these currents. Subtract additional 10mV for simultaneous system returns+bias and unmodelled pin inductive spikes; no cable allowance inside receptacle target.
   bvec=Z@np.r_[np.zeros(ncap),base,0];bvec=bvec[-1]-bvec;wf=waveform+np.r_[bvec,(Z@np.r_[np.zeros(ncap),base,0])[-1]];sel=[8,9,10,11,12,13];mn=np.min(wf[:,sel],axis=0);mx=np.max(wf[:,sel],axis=0);current=sum(base)+np.fft.irfft(-g*v[:,-2]*np.fft.rfft(wave),n=N);current-=current[0]-sum(base);di=np.diff(current)/dt*1e-6
   rows.append(dict(orient=ori,corner=corner,profile=load,fc_kHz=f[ii]/1e3,phase_margin_deg=margin,command_current_A=[float(min(current)),float(max(current))],command_slope_A_us=[float(min(di)),float(max(di))],min_V={n:lo+v-.010 for n,v in zip(names,mn)},max_V={n:hi+v+.010 for n,v in zip(names,mx)},dc_bound=[lo,hi],transfer_end_faces='0.075 mm^2 actual native'))
# Same small-signal network must first reproduce the order of the published EVM 3-to-6 A/1 A per us trace at the *EVM* capacitor. Do not claim a new bench test.
w=pulse(3e-6,.0005,3e-6);check=[]
for y in (0,1.2):
 z=-1/(1+T)/(s*110e-6/(1+s*110e-6*.002)+y);z[0]=0;q=np.fft.irfft(z*np.fft.rfft(3*w));check.append([float(q.min()),float(q.max())]);assert max(abs(q.min()),abs(q.max()))<.11
out.write_text(json.dumps(dict(board_sha256=json.loads(src.read_text())['board_sha256'],matrix_sha256={o:hashlib.sha256(Path(str(src)+'.z'+o).read_bytes()).hexdigest() for o in ('00','01','10','11')},EVM_Fig5_10_prediction_V=check,note='digitized typical EVM sensitivity; no silicon or hot step guarantee',rows=rows),indent=1)+'\n');print('conditional DC band',lo,hi)
for p in profiles:
 r=[row for row in rows if row['profile']==p];print(p,'mins',[round(min(j['min_V'][n] for j in r),4) for n in names], 'max',max(j['max_V']['BUCK']for j in r),'minPM',min(j['phase_margin_deg']for j in r))
