"""Box/convex-hull extrema for a linear network, not a sweep of typical operating points.
Column = response to full current of one branch. All branch fractions vary independently in [0,1];
all convex splits of a device's current among the listed power/return electrodes are included.
"""
import numpy as np
from loads import loads

def screen(Z,ids,nets,obs,links,inp,hostpairs,mode,kind,cm,fb,lo,hi,gain,keys):
 def column(a,b,amps):return amps*(Z[:,ids[b]]-Z[:,ids[a]])
 def vec(a,b):
  y=np.zeros(len(Z));y[ids[a]]+=1;y[ids[b]]-=1;return y
 vv={k:vec(a,b) for k,(a,b) in obs.items()};sources={k:'U1003.2' if nets[a]=='/Audio/MIC_2V5' else 'CM-' for k,(a,b) in obs.items()}
 feeds={k:vec(r,obs[k][0]) for k,r in sources.items()};returns={k:vec(obs[k][1],r) for k,r in sources.items()}
 contacts={a+':'+b:vec(a,b)/r for a,b,r in links if a=='CM-' or b in ('CM-','CM+')}
 refs=[vec(a,b) for a,b in [('P0+','P0-'),('P1+','P1-'),('CC0','P0-'),('CC1','P1-'),('CM+','CM-'),('U508.7','R508.1'),('R509.2','U508.2'),('U530.4','U530.21'),('U22.30','U22.31'),('U530.2','U530.21'),('U12.2','U12.3'),('U508.1','U508.2')]]
 # Last two differences include both rails' actual GNDs; compare the SD receiver noise allowance separately.
 logic_gnd={a+':'+b:vec(a,b) for a in ('R1002.2','R1003.2','R1007.2','R1006.2','R1009.2','U1001.3','CM-','U1005.2') for b in ('U1002.3','U1002.11','U1002.15','U1002.17','U1004.2','CM-') if a!=b};G=np.array([*vv.values(),*feeds.values(),*returns.values(),*contacts.values(),*logic_gnd.values(),vec('U1001.3','U1005.2'),vec('U1001.3','U1004.2')]); H=np.array(refs)
 def add(bounds,F,cols):
  c=F@np.array(cols).T;bounds[0]+=np.minimum(c.min(axis=1),0);bounds[1]+=np.maximum(c.max(axis=1),0)
 L=np.zeros((2,len(G))); host=np.tile(H@(Z@inp),(2,1))
 # Local rails: independent 0..full at every incumbent host, boost and pack/servo return injection (even
 # physically inconsistent combinations); this bounds incidental GND shifts at no load, partial load or start.
 for a,b,i in hostpairs:add(L,G,[column(a,b,i)])
 # Matched USB service: both VBUS currents, both CC currents, non-CM ballast and incumbent loads unchanged;
 # CM input itself may fall below stressed 2.95 A. Use the same change on the pack-return current in RUN/PULSE.
 cmcol=column('CM+','CM-',-cm)
 if kind!='host':cmcol+=column('Q202.3','U500.3',-cm*5.25/(.85*9.7))
 add(host,H,[cmcol]);
 for a,b,mA in loads(mode):
  ab=[(a,b)]
  if a.startswith('U1002.'):
   ab=[('U1002.'+p,'U1002.'+q) for p in ('7','8') for q in ('3','11','15','17')]
  if a=='J105.10':ab=[(a,'J105.5'),(a,'J105.9')]
  if a=='CN1.39' and b=='J105.9':ab=[(a,t) for t in ('J105.5','J105.9','J103.1','CM-','U23.7','U24.3','R1006.2','U800.3','U801.3')]
  if a=='CN1.39' and b=='U1004.2':ab=[(a,t) for t in ('U1004.2','U1002.3','U1002.11','U1002.15','U1002.17','U1000.8','CM-','R1002.2','R1003.2','R1007.2')]
  if a=='U22.8':ab=[(a,'U22.'+q) for q in ('13','28','31')]
  cols=[column(p,q,mA*.001)+(column('U1003.1','U1003.2',mA*.001) if nets[a]=='/Audio/MIC_2V5' else 0) for p,q in ab]
  add(L,G,cols);add(host,H,cols)
 n=len(vv);c=len(contacts);mag=lambda z:np.abs(z).max(axis=0)
 nom=np.array([2.45 if r=='U1003.2' else 3.135 for r in sources.values()]);nh=np.array([2.55 if r=='U1003.2' else 3.465 for r in sources.values()]);feedback=mag(host[:,5:7]);extra=feedback[0]+gain*feedback[1]+(1+gain)*.00052*fb
 padlo=dict(zip(vv,nom+L[0,:n]));padhi=dict(zip(vv,nh+L[1,:n]));cuts={k:[1000*L[1,n+i],1000*L[1,2*n+i]] for i,k in enumerate(vv)} # separate maxima need not coincide
 hn=('U530.IN2','U22.VDD5','U530.IN1','U12.IN','U508.VIN');hlo=host[0,7:]+[lo-extra,lo-extra,4.96,4.96,4.96];hhi=host[1,7:]+[hi+extra,hi+extra,5.23,5.23,5.23]
 return dict(host_device=dict(zip(hn,zip(hlo,hhi))),padlo=padlo,padhi=padhi,worst_feed_return_mV=cuts,contact_abs_A=dict(zip(contacts,mag(L[:,3*n:3*n+c]))),logic_ground_abs_mV=dict(zip(logic_gnd,1000*mag(L[:,3*n+c:-2]))),mic_relative_gnd_mV=list(1000*mag(L[:,-2:])),hostlo=dict(zip(keys,host[0,:5]+[4.96,4.96,lo-extra,lo-extra,4.96])),hosthi=dict(zip(keys,host[1,:5]+[5.23,5.23,hi+extra,hi+extra,5.23])))
