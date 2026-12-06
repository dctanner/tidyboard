"""Enumerate installed RUN thresholds (actual divider including ALERT pull-up). Resistances in ohms, voltages in volts. Bounds requiring screening are explicitly labelled in README."""
from itertools import product
from math import exp,log,sqrt
import json
BIAS=.040 # Max allowed whole unsensed upstream in RUN, a qualification ceiling, not a measured current.
R=(30100,61900,301000,10000)
def trip(v):
 result=[]
 # 5m 1%, 75 ppm/K; INA301A2 ±0.15%,10 ppm/K. Add ±0.1% assembly/age shunt budget only with incoming/age screen.
 for a,b,c in product((-1,1),repeat=3):
    sh=.005*(1+a*(.01+.0045+.001));gain=50*(1+b*(.0015+.0006));off=(50+30+5+12+15)*1e-6 # Vos+drift+PSRR+CMRR+screened land/thermo
    result.append((v/gain+c*off)/sh)
 return min(result),max(result)
def static():
 early=[];fast=[];late=[];times=[]
 for a,b,c in product((-1,1),repeat=3):
    early+=list(trip(20500*(1+a*.0025)*80e-6*(1+b*.01)+c*.004))
 for signs in product((-1,1),repeat=8):
    a,b,c,d,e,f,g,h=signs;ra,rb,rt,rp=[r*(1+s*t) for r,s,t in zip(R,(a,b,c,d),(.0025,.0025,.0025,.02))];ref=2.5+e*.020;va=4.95+f*.30;leak=g*.22e-6;vos=h*.006
    gh=1/ra+1/rb+1/(rt+rp);high=(ref/ra+va/(rt+rp)+leak)/gh
    # When high, D934 can source a little extra current from MC_CLEAR_N before the normal F pull-up's voltage drop. Worst 5.25 V with zero Rpull too.
    fast+=list(trip(high+vos));fast+=list(trip((ref/ra+va/rt+leak)/(1/ra+1/rb+1/rt)+vos))
    for low_alert in (0,.30):
      gl=1/ra+1/rb+1/rt;lo=(ref/ra+low_alert/rt+leak)/gl;late+=list(trip(lo+vos))
      # At a whole-pack 7.0 A event, sense can be as low as 6.96 A. Solve the resistor network exactly for threshold crossing after early comparator propagation.
      sig=(7.0-BIAS)*.005*(1-.0155)*50*(1-.0021)-(.000112*50*(1+.0021));cap=2.5e-6 # Effective C935 screen 1.35..2.50uF
      if high+vos>sig>lo+vos:times.append((cap/gl)*log((high-lo)/(sig-vos-lo)))
      elif sig<=lo+vos:times.append(float('inf'))
 return {'early_run_A':[min(early),max(early)],'fast_run_A':[min(fast),max(fast)],'persistent_run_A':[min(late),max(late)],'AON_max_required_A':BIAS,'early_whole_pack_upper_A':max(early)+BIAS,'fast_whole_pack_upper_A':max(fast)+BIAS,'worst_threshold_decay_at_whole_7A_s':max(times),'shunt_loss_at_7A_W':49*.005*1.0155}

def trace(samples,dt=.0001):
    """Analog transfer at nominal populated values; no measurement of Q900 SOA or mechanical stop. Sample tuple: total pack demand A BEFORE shed, motor A reflected at pack, actual cable forward A, host level, SW900 level, Vin.
    Explicit finite electrical switching times instead of instantaneous disappearance. Test adverse stuck-load case independently.
    """
    p=motor=False;prev=False;v=1.9;out=[];pc=False;ec=mc=0.;vp=2.5;ap=5.;ra,rb,rt,rp=R
    for demand,motorinput,cable,host,sw,vin in samples:
        edge=sw and not prev;prev=sw;healthy=vin>=10.4;effective=(demand if p else BIAS)-(0 if motor or not p else motorinput);i=max(0,effective-BIAS);s=.25*i
        pc=s>(1.64-.05 if pc else 1.64);g=1/ra+1/rb+1/(rt if pc else rt+rp);target=(vp/ra+(.12/rt if pc else ap/(rt+rp)))/g;v=target+(v-target)*exp(-dt*g/2.2e-6)
        hard=s>v;ec=ec+dt if hard or not healthy else 0.;mc=mc+dt if pc or (motor and cable>1.4544) or not host or not healthy else 0.
        if ec>=.0002 or not healthy:p=False # 0.2ms is illustrative only: apply external gate-Q900 turn-off residual separately
        if mc>=.0002 or not p:motor=False
        if edge and healthy and not hard and not pc:
            was=p;p=True
            if host and was:motor=True
        out.append((p,motor,pc,hard,round(v,5),round(i,4)))
    return out
if __name__=='__main__':print(json.dumps(static(),indent=2))
