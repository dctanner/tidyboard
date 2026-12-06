"""Offline control oracle. Only the analog motor ceiling and external reset latch exist in the first native ECO. No actuator firmware.
A sample is an upper-interval envelope, not an asynchronous point sample. Drift and dynamic reservations must be attested separately.
"""
from dataclasses import dataclass
from itertools import product
from collections import deque
from math import ceil,floor,sqrt,isfinite

def motor_corner():
    # ±60 K from 25°C, R930 WSK 10 mΩ 0.1%, RT0603B R931 25 ppm/K, INA301A2 SBOS713A §6.5.
    # PSRR from 5V ±0.5 V; CMRR for 12 V ±1.2 V. Guard off/rail collapse is not an admitted operating corner.
    v_input=(50+60*.5+.5*10+1.2e6/10**(106/20))*1e-6
    out=[]
    for sr,si,sc,sv,ss,sg in product((-1,1),repeat=6):
        ref=9090*(1+sr*(.001+25e-6*60))*80e-6*(1+si*.01)
        gain=50*(1+sg*(.0015+10e-6*60))
        shunt=.010*(1+ss*(.001+35e-6*60))
        out.append(((ref+sc*.004)/gain+sv*v_input)/shunt)
    return min(out),max(out)

def pack(rail,motor,vin=9.70,eta=.85):
    return (5.25*rail+12.25*(motor+.045))/(vin*eta)+.020

def inference_counterexample():
    # Same observed pack I, motor I, actual Vpack; both efficiencies only specified 85..100%.
    # Even ignoring ripple, unequal efficiency alone makes 5 V unidentifiable.
    p,v,m=5.55,11.25,2.5
    return [((p-.020)*v-(m+.045)*12.25/em)*eb/5.25 for em,eb in ((.85,.85),(1.,1.))]

def five_envelope(indicated,*,temp=60.,stale=False,valid_cal=True,slew_A_per_ms=.010,latency_ms=1.2,ripple_A=.004):
    """BVN-Z-R0005-1.0 + INA228, high resolution read register, two-point calibration. REQUIREMENTS, not native measured bounds.
    Calibration at 25°C leaves ±.1% scale + ±1µV residual, ±.1% lifetime/reflow, ADC PSRR is budgeted separately in µV/V below.
    No grant outside shunt's 20..60°C specified TCR interval, stale sample, bad cal or invalid dynamic bound.
    """
    if stale or not valid_cal or not all(isfinite(x) for x in (indicated,temp,slew_A_per_ms,latency_ms,ripple_A)) or not 20<=temp<=60 or min(slew_A_per_ms,latency_ms,ripple_A)<0:return float('inf')
    dt=abs(temp-25);gain=.001+.001+(50+20)*1e-6*dt
    # ADC offset drift 10 nV/K; ±1uV calibrated zero, ±0.5uV/V * 0.5 V, common-mode rejection 154dB over 7V.
    additive=(1e-6+10e-9*dt+.5e-6*.5+7/10**(154/20)+.5*78.125e-9)/.0005
    return (indicated+additive)/(1-gain)+slew_A_per_ms*latency_ms+ripple_A

@dataclass(frozen=True)
class Sample:
    five:float; pack_hi:float; motor_hi:float
    proof:bool=True; grant_mobile:bool=True; valid:bool=True; vin:float=10.; supported:bool=True

class Oracle:
    """One frame = certified 1 ms peak envelope. Sliding RMS uses integer mA²·ms, rounds upward. Unknown history starts full; no favorable reset.
    External latches model SW900 edge, not a remotely settable permission. This is not an implementation of fault dynamics or load control.
    """
    N=10000
    def __init__(self):
        self.q=deque([7000**2]*self.N); self.ss=sum(self.q);self.quiet=0; self.pack_trip=True;self.mot_trip=True;self.armed=False;self.sw=False;self.age=0;self.budget=0;self.recover=0
    def step(self,s,*,switch=False,host=True,slot=False):
        edge=switch and not self.sw;self.sw=switch
        finite=all(isfinite(v) for v in (s.vin,s.five,s.pack_hi,s.motor_hi));ok=finite and s.valid and s.proof and s.vin>=9.70 and min(s.five,s.pack_hi,s.motor_hi)>=0
        mb=ceil(s.motor_hi*1000) if finite else 10000;pb=ceil(s.pack_hi*1000) if finite else 10000;self.ss-=self.q.popleft();self.q.append(pb*pb);self.ss+=pb*pb
        healthy=ok and s.supported and s.motor_hi<=.05 and s.pack_hi<=.20 and s.five<=.20 and not host
        self.quiet=min(500,self.quiet+1) if healthy else 0
        # A reset requires one physical edge after 500 consecutive quiet frames. A held switch or a host arm command cannot clear a fault.
        if edge and self.quiet==500:self.pack_trip=self.mot_trip=False;self.armed=False
        if not ok or pb>8000 or self.ss>self.N*7000**2:self.pack_trip=self.mot_trip=True
        hi5=five_envelope(s.five,stale=not s.valid);mobile=s.grant_mobile and hi5<=4.5
        if hi5>7.0:self.mot_trip=True
        if slot and not self.recover and not self.budget and not self.pack_trip and not self.mot_trip:self.budget=950;self.recover=10100
        peak=self.budget>0;self.budget=max(0,self.budget-1);self.recover=max(0,self.recover-1)
        if pb>7000 and not peak:self.pack_trip=self.mot_trip=True
        if mb>((3000 if peak else 2500) if mobile else (2000 if peak else 1400)):self.mot_trip=True
        if not host or self.mot_trip or self.pack_trip:self.armed=False
        if edge and host and s.supported and ok and not self.mot_trip and not self.pack_trip:self.armed=True
        return dict(main=not self.pack_trip,motor=self.armed and not self.mot_trip,mobile=mobile,peak=peak)
