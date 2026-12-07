"""Incremental node voltages about separate CM5/LDO/CC nominal sources, shared physical return.
Mirror the d227539 compact-bias/hot.py 2.95 A distributed host case AND pack ground injections;
compare control to signed CAM run before applying 3V3 loads. DC hot sensitivity, not startup simulation.
"""
from pathlib import Path
import itertools as it,json,sys
import numpy as np
import scipy.linalg as la
from scipy.sparse.csgraph import connected_components
from loads import MODES,loads,admitted
from bounds import screen
W=Path(sys.argv[1]); area=sys.argv[2]; src=np.load(W/('ports'+area+'.npz')); ids=json.loads(str(src['ids'])); nets=json.loads(str(src['nets'])); A0=src['A']; size=A0.shape[0]; pins0=list(ids); extras=['P0+','P1+','P0-','P1-','CC0','CC1','CM+','CM-'];ids.update({s:size+i for i,s in enumerate(extras)});N=size+len(extras)
from native import C
mesh=C/'mesh2'; signed=json.load(open(mesh/('hot'+area+'.json'))); fb=src['fb'].item()
OBS={'mux':('U1000.16','U1000.8'),'amp7':('U1002.7','U1002.3'),'amp8':('U1002.8','U1002.11'),'amp_EP':('U1002.7','U1002.17'),'amp_G15':('U1002.8','U1002.15'),'LDO_IN':('U1003.1','U1003.2'),'mic':('U1001.5','U1001.3'),'buffer':('U1004.5','U1004.2'),'comparator':('U1005.4','U1005.2'),'J105g5':('J105.10','J105.5'),'J105g9':('J105.10','J105.9'),'J103':('J103.2','J103.1'),'U22':('U22.8','U22.31'),'IMU':('U23.8','U23.7'),'mag':('U24.5','U24.3'),'VREF_land':('CN1.39','CM-'),'SD_if_enabled':('J104.4','J104.6'),'servo_OD':('U800.5','U800.3'),'servo_RX':('U801.5','U801.3')}
for pos,neg in it.product(('7','8'),('3','11','15','17')):
 ab=('U1002.'+pos,'U1002.'+neg)
 if ab not in OBS.values(): OBS['amp'+pos+'g'+neg]=ab
OBS['reference_divider_supply']=('R1008.1','R1009.2')
OBS.update({'IMU_IO':('U23.5','U23.6'),'mag_IO':('U24.6','U24.3'),'U7_in':('U7.5','U7.2'),'LED_logic':('U16.5','U16.3')})
trim=14_300*(1+.0005)*(1+.001);gain=trim/(1800*(1-.0002)*(1-.0005));lo=min(.591,.6*(1-.042))*(1+14300*(1-.0005)*(1-.001)/(1800*(1+.0002)*(1+.0005)))-30e-9*trim-.025;hi=max(.609,.6*(1+.002))*(1+gain)+30e-9*trim+.025
keys=('j530','j611','cc530','cc611','cm5'); rows=[]; base_error=0
for flips,contact in it.product(it.product(range(2),repeat=2),('both','42-open','43-open')):
 A=np.zeros((N,N));A[:size,:size]=A0;links=[]
 def R(a,b,ohm):
  i,j=ids[a],ids[b];y=1/ohm; A[i,i]+=y;A[j,j]+=y;A[i,j]-=y;A[j,i]-=y;links.append((a,b,ohm))
 R('U508.7','U508.2',1e-6); R('U1003.5','U1003.2',1e-6); R('U7.1','U7.5',.15) # hypothetical SD switch on; monitor enabled rail only
 for pin in ('42','43'):
  if contact!=pin+'-open':R('CM-','CN1.'+pin,.09)
 for a,b in it.product([2,3],[14,15]):R('U530.'+str(a),'U530.'+str(b),.055*4)
 R('U12.2','U12.5',.068)
 for j,(port,u,cc,ron) in enumerate([('J530','U530.4',('U530.11','U530.13'),.60),('J611','U22.30',('U22.2','U22.1'),1.25)]):
  for q in ('A4','A9','B4','B9'):R(port+'.'+q,f'P{j}+',.050)
  for q in ('A1','A12','B1','B12'):R(port+'.'+q,f'P{j}-',.050)
  R(u,cc[flips[j]],ron);R(port+'.'+'AB'[flips[j]]+'5',f'CC{j}',.050)
 for k in pins0:
  if k.startswith(('CN1.','CN2.')) and nets[k] in ('+5V','GND'):R(k,'CM+' if nets[k]=='+5V' else 'CM-',.09)
 fixed=[ids[k] for k in ('U500.3','U500.4')];_,lab=connected_components(A,directed=False);keep=np.isin(lab,lab[fixed]);keep[fixed]=False
 lu=la.lu_factor(A[keep][:,keep]); Z=np.zeros((N,N));Z[np.ix_(keep,keep)]=la.lu_solve(lu,np.eye(keep.sum()))
 # Inject 3V3 current returned to the actual carrier GND; LDO transfers input current, not watts / guessed efficiency.
 for orig in signed['rows']:
  cm=orig['CM5_A'];cc1=orig['VCONN1_A'];kind=orig['mode'];
  if cm!=2.95 or orig['flips']!=list(flips) or not orig['loaded']:continue
  inp=np.zeros(N);hostpairs=[]
  def pair(vec,a,b,amps):
   vec[ids[a]]-=amps;vec[ids[b]]+=amps
   if vec is inp:hostpairs.append((a,b,amps))
  aux=.00187+.097+.25+cc1;auxin=aux*5.50/(4.75*.85);fan=.945-(cc1-.2)-(auxin-aux+.00087); assert fan>=.35 and abs(orig['rail_A']-8.50)<1e-8
  for a,b,i in [('CM+','CM-',cm),('U12.5','U12.3',.0007),('U12.2','U12.3',.0003),('U530.5','U530.21',.001),('U22.30','U22.31',.098),('R508.1','R509.2',.00052),('U530.4','U530.21',.00035),('P0+','P0-',1.5),('P1+','P1-',1.5),('CC0','P0-',.25),('CC1','P1-',cc1),('J101.1','J101.3',.50),('J101.2','J101.3',.50),('U11.4','U11.2',.055),('J102.1','J102.3',fan),('U508.1','U508.2',auxin)]:pair(inp,a,b,i)
  if kind!='host':
   mot=2 if kind=='run' else 3
   for a,b,i in [('U510.9','J800.1',mot),('U510.9','R921.2',.045),('Q202.3','U510.9',12.25*(mot+.045)/(.85*9.7)),('Q202.3','U500.3',5.25*8.50/(.85*9.7)),('Q202.3','TP901.1',.020)]:pair(inp,a,b,i)
  for mode in MODES:
   side=0; ext=screen(Z,ids,nets,OBS,links,inp,hostpairs,mode,kind,cm,fb,lo,hi,gain,keys)
   I=inp.copy();x=loads(mode,side); total=sum(t for _,_,t in x)*.001; amp=sum(t for a,b,t in x if a.startswith('U1002.'))*.001
   if mode=='challenge':
    assert total<.300 and amp==.220
    try: admitted(total,amp)
    except ValueError: pass
    else: raise AssertionError('excessive amplifier accepted')
    reflected=(3.465*total+1.89*.100)/(4.75*.80)
   else:reflected=admitted(total,amp,gpio=sum(i for a,ret,i in x if a=='CN1.39'))
   for a,b,mA in x:
    assert nets[a] in ('+3V3','SD_PWR','/Audio/MIC_2V5') and (b=='CM-' or nets[b]=='GND')
    pair(I,a,b,mA*.001)
    if nets[a]=='/Audio/MIC_2V5':pair(I,'U1003.1','U1003.2',mA*.001)
   v=np.zeros(N);assert not any(I[i] for i in range(N) if not keep[i] and i not in fixed);v[keep]=la.lu_solve(lu,I[keep]);kcl=max(abs((A@v-I)[keep]));assert kcl<2e-7
   def dv(a,b):return v[ids[a]]-v[ids[b]]
   extra=abs(dv('U508.7','R508.1'))+gain*abs(dv('R509.2','U508.2'))+(1+gain)*.00052*fb
   dVs=[dv('P0+','P0-'),dv('P1+','P1-'),dv('CC0','P0-'),dv('CC1','P1-'),dv('CM+','CM-')]; hostlo=dict(zip(keys,np.array(dVs)+[4.96,4.96,lo-extra,lo-extra,4.96]));hosthi=dict(zip(keys,np.array(dVs)+[5.23,5.23,hi+extra,hi+extra,5.23]));
   if mode=='control':base_error=max(base_error,max(abs(hostlo[k]-orig['contact_volts_lo'][k]) for k in keys))
   # Observe both power and return at each point with common CM5- (or local LDO GND) reference.
   pads={};splits={}
   for name,(a,b) in OBS.items():
    mic=nets[a]=='/Audio/MIC_2V5'; r='U1003.2' if mic else 'CM-';value=2.45 if mic else 3.135;pads[name]=value+dv(a,b);splits[name]=[-1000*dv(a,r),1000*dv(b,r)]
   current=lambda a,b,r:dv(a,b)/r
   contacts={a+':'+b:current(a,b,r) for a,b,r in links if b in ('CM+','CM-') or a=='CM-'}
   assert abs(sum(i for k,i in contacts.items() if k.startswith('CM-:'))-total)<1e-6
   rows.append(dict(box=ext,mode=mode,kind=kind,side=side,cc=cc1,flips=flips,contact=contact,total=total,reflected=reflected,pads=pads,split_mV=splits,hostlo=hostlo,hosthi=hosthi,contacts=contacts,kcl=kcl))
assert base_error<.001,base_error
with open(W/('rows'+area+'.json'),'w') as f:json.dump(dict(area=area,mesh_nodes=int(src['size']),baseline_delta_V=base_error,rows=rows),f,separators=(',',':'))
print(area,'cases',len(rows),'control delta vs signed (V)',base_error)
