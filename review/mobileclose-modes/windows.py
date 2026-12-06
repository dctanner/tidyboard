"""Apparatus-independent threshold ledger on fitted values (A/V/ohm/s). Deliberately includes negative controls."""
from itertools import product
import timing
from math import inf,log,sqrt,ceil
import json
sg=(-1,1)
def extent(xs):return [min(xs),max(xs)]
def motor(age):
 return extent([((19600*(1+a*.0025)*80e-6*(1+b*.01)+c*.004)/(50*(1+d*.0021))+e*.000112)/(.010*(1+f*(.001+.0021+age))) for a,b,c,d,e,f in product(sg,repeat=6)])
def pack(v):return [(v/(50*(1+a*.0021))+b*.000112)/(.005*(1+c*.0155)) for a,b,c in product(sg,repeat=3)]
def legacy_decay():
 times=[]
 for a,b,c,d,e,f,g,h in product(sg,repeat=8):
  ra=30100*(1+a*.0025);rb=61900*(1+b*.0025);rt=301000*(1+c*.0025);rp=10000*(1+d*.02);ref=2.5+e*.020;va=4.95+f*.30;leak=g*.22e-6;vos=h*.006;sig=6.96*.005*(1-.0155)*50*(1-.0021)-.000112*50*(1+.0021)
  for rph in [0,rp]:
   hi=(ref/ra+va/(rt+rph)+leak)/(1/ra+1/rb+1/(rt+rph));gl=1/ra+1/rb+1/rt
   for al in [0,.3]:
    lo=(ref/ra+al/rt+leak)/gl;times.append(2.5e-6/gl*log((hi-lo)/(sig-vos-lo)))
 return max(times)
def limits():
 early=[];fast=[];slow=[];times=[];ov=[]
 for a,b,c in product(sg,repeat=3):early+=pack(25500*(1+a*.0025)*80e-6*(1+b*.01)+c*.004)
 for v in product(sg,repeat=8):
  a,b,c,d,e,f,g,h=v;ra=20000*(1+a*.0025);rb=90900*(1+b*.0025);rt=301000*(1+c*.0025);rp=10000*(1+d*.02);ref=2.50+e*.020;va=4.95+f*.30;leak=g*.22e-6;vos=h*.006
  # D934-assisted and normal initial voltages; low-alert extremes. Time is to threshold, NOT current clear time.
  for rph in [0,rp]:
   hi=(ref/ra+va/(rt+rph)+leak)/(1/ra+1/rb+1/(rt+rph));fast+=pack(hi+vos)
   for al in [0,.30]:
    gl=1/ra+1/rb+1/rt;lo=(ref/ra+al/rt+leak)/gl;slow+=pack(lo+vos);sig=(8.5-.04)*.005*(1-.0155)*50*(1-.0021)-.000112*50*(1+.0021)
    times.append(0 if hi+vos<=sig else 2.50e-6/gl*log((hi-lo)/(sig-vos-lo)) if sig>lo+vos else inf)
  ov.append((ref+vos+leak*8050)*(1+40200*(1+a*.0025)/(10000*(1+b*.0025))))
 r={'uncorrected_donor_recomputed_decay_at_7A_s':legacy_decay(),'cable_analog_lifetime_screen_A':motor(.001),'cable_analog_manufacturer_life_A':motor(.06),'pack_forward_early_A':extent(early),'pack_main_fast_A':extent(fast),'pack_main_persistent_A':extent(slow),'at_pack_8p5A_threshold_decay_s_both_initials':max(times),'independent_early_ov_input_V':extent(ov),'u905_min_OVLO_input_V':(1.183-1.1e-6*9200)*(1+100000*(1-.0025)/(10000*(1+.0025))),'R918_screen_required_A':[3.10,3.58],'R918_nominal_3334over1000_A':3.334,'C908_timeout_ms':[.95e-9*1.286/2.5e-6*1000,1.05e-9*1.741/1.2e-6*1000], 'normal_peak_s_upper':float(timing.burst-50)/1000,'stalled_clock_peak_upper_with_25ms_wdt_and_5ms_tail':float(timing.burst)/1000,'earliest_reissue_s':float(timing.start_min)/1000,'operating_examples':[]}
 # Expected at hard pins. Here reproduce finite-interior examples for the commanded maxima; explicit physical limit counterexample.
 for label,p,pk,rail,m,stage in [('mobile steady',6.795,6.795,4.500,2.500,2500),('mobile pulse',7.537,7.537,4.500,3.000,3000),('USB steady',6.752,6.752,7.000,1.400,1400),('USB pulse',7.644,7.644,7.000,2.000,2000)]:
  # Expose most pessimistic finite double-sided sensor displacement PLUS decision reserve, relative to actual bus load.
  hi5=(rail*1000*1.0045+8)/.9955+10 # upper incl two ceiling operations + 3mA dynamic each
  him=(m*1000*1.0025+24)*1.0025+24;hip=((p*1000-40)*1.0025+19)*1.0025+74
  r['operating_examples'].append(dict(case=label,pack_hi_mA=hip,five_hi_mA=hi5,motor_hi_mA=him,admit_all_exact_edges=hi5<=rail*1000 and him<=stage))
 def fivehi(loads):return sum(ceil((ceil(i*1000*1.0045+2)+2)/.9955)+3 for i in loads)
 r['five_worst_case_fixed_mA']={str(loads):fivehi(loads) for loads in [(3.59,.85),(3.359,3.561),(3.58,.85),(3.35,3.55),(3.60,.90),(3.439,3.561)]};r['mcu_silicon_slew_and_current_limits_not_tested']=True
 assert r['cable_analog_lifetime_screen_A'][0]>3.0 and min(early)>7.644 and max(ov)<r['u905_min_OVLO_input_V'] and min(ov)>12.25
 return r
if __name__=='__main__':print(json.dumps(limits(),indent=2,allow_nan=False))
