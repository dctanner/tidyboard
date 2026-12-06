"""Signed INA228 register-level transfer and two deliberately DISTINCT contracts.
Never a substitute for a hard branch disconnect, or a guaranteed peak/RMS limiter.
Errors are acceptance requirements for the complete landed channels, not guaranteed silicon INL/noise.
"""
from dataclasses import dataclass
from math import ceil,floor
from pathlib import Path
import hashlib,json
R=.005;LSB=78.125e-9;G=.0045;A=.002
# All series errors worst-sign; each member is qualified over 0..110 C in service, stabilized at 55 C for calibration.
G_TERMS={'WSK residual TCR @55 K':35e-6*55,'INA residual gain drift @55 K':20e-6*55,'landed reference/fit':.00045,'inter-check aging/strain':.0008,'calibration rounding/margin':.0002}
A_TERMS_UV={'landed zero incl. initial offset':1.8,'offset temp drift':.55,'PSRR allocated change':.7,'CMRR change':.12,'INL+noise hard acceptance (not typical ENOB)':2.5,'thermal EMF residual':2.,'leakage/zero drift over service interval':1.8,'rounding+reserve':.53}
assert sum(G_TERMS.values())<=G and sum(A_TERMS_UV.values())<=A*R*1e6+.00001
@dataclass(frozen=True)
class Frame:
 addr:int; raw:int; bus:float=5.15; fresh:bool=True; age_us:int=600; diag:bool=True; cfg_ok:bool=True; cal_ok:bool=True

def make(addr,actual,sign=0):
 # Convert source voltage R*I to register bits, with INDEPENDENT sign corners; include quantization in offset allowance.
 indicated=actual+sign*(G*abs(actual)+A-LSB/(2*R));return Frame(addr,(max(-524288,min(524287,round(indicated*R/LSB)))&0xfffff)<<4)
def decode(f):
 if not isinstance(f,Frame) or not (0<=f.raw<=0xffffff) or f.raw&15 or not(f.fresh and f.diag and f.cfg_ok and f.cal_ok and 0<=f.age_us<=4272 and 4.70<=f.bus<=5.55):raise ValueError('invalid channel/state')
 u=f.raw>>4;v=u-(1<<20) if u&(1<<19) else u
 if abs(v)>=524286:raise ValueError('saturated')
 return v*LSB/R

def observe(frames,mode,policy):
 if mode not in ('mobile','usb') or policy not in ('strict','separated') or len(frames)!=2 or [f.addr if isinstance(f,Frame) else None for f in frames]!=[0x40,0x41]:return {'grant':False,'why':'mode, missing sensor or wrong address'}
 try:a,b=map(decode,frames)
 except ValueError as e:return {'grant':False,'why':str(e)}
 if min(a,b)<-.010:return {'grant':False,'why':'reverse: no netting','signed_A':[a,b]}
 ub=sum(max(0,(x+A)/(1-G)) for x in (a,b));pos=sum(max(0,x) for x in (a,b));cap=4.5 if mode=='mobile' else 7.;threshold=(4.530 if mode=='mobile' else 7.040)
 return dict(signed_A=[a,b],positive_A=pos,upper_A=ub,grant=ub<=cap if policy=='strict' else pos<=threshold,policy=policy,maximum_true_admitted_A=cap if policy=='strict' else (threshold+2*A)/(1-G))

def cases():
 # Source-bound fixture: actual U500 output and U635 output partition, not battery draw or motor state proxies. At full host 3+0.461+0.100 A simultaneous above and beyond VBUS.
 rows=[]
 for mode,split,tag in [('mobile',(3.65,.85),'requested'),('mobile',(3.71,.85),'over4.56'),('mobile',(3.59,.85),'guarded'),('usb',(3.439,3.561),'requested'),('usb',(3.519,3.561),'over7.08'),('usb',(3.359,3.561),'guarded'),('usb',(-1.,7.5),'cancel')]:
  for i,j in [(-1,-1),(-1,1),(1,-1),(1,1)]:
   f=[make(0x40,split[0],i),make(0x41,split[1],j)];strict=observe(f,mode,'strict');sep=observe(f,mode,'separated');rows.append(dict(mode=mode,case=tag,actual_A=split,actual_shunt_mV=[x*R*1000 for x in split],register_hex=[f'{x.raw:06x}' for x in f],corner=[i,j],strict=strict,separated=sep));assert (tag not in ('over4.56','over7.08','cancel') or not(strict['grant'] or sep['grant']));assert tag!='guarded' or strict['grant'];assert tag!='requested' or sep['grant']
 for bad in [None,Frame(0x41,0,bus=0),Frame(0x41,0,age_us=4273),Frame(0x41,0,diag=False),Frame(0x41,0,cfg_ok=False),Frame(0x41,0x7ffff0),Frame(0x41,0x800000),Frame(0x41,0,cal_ok=False),Frame(0x41,0,fresh=False),Frame(0x41,1),Frame(0x40,0)]:assert not observe([make(0x40,3.4),bad],'usb','strict')['grant']
 return rows
if __name__=='__main__':
 bp=Path(__file__).resolve().parents[2]/'hardware/mobileclose-monitor/tidyboard.kicad_pcb';print(json.dumps(dict(board_sha256=hashlib.sha256(bp.read_bytes()).hexdigest(),adc='INA228AIDGSR, ±40.96 mV',reference_ohm=R,gain_budget=G_TERMS,offset_budget_uV=A_TERMS_UV,results=cases()),indent=1))
