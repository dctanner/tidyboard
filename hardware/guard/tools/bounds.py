#!/usr/bin/env python3
"""Conservative corner allocations, conditional on the measured envelope in README.md."""
from itertools import product
from math import log,sqrt
for name,rt in [('hard',29.4e3),('warning',34e3)]:
    for edge,vo in [('fall',(4.65,5.25)),('rise',(0,.90))]:
        corners=[]
        for a,b,f,v,r,i in product(*[(x*.9975,x*1.0025) for x in (rt,10e3,332e3)],vo,(2.474,2.526),(-20e-9,20e-9)):
            corners.append(r*(1+a/b+a/f)-v*a/f+i*a)
        print(f'{name} {edge}: {min(corners):.3f} .. {max(corners):.3f} V at TP900')
        if name=='hard' and edge=='fall': assert min(corners)-.30-.10>9.0
        if name=='warning' and edge=='fall': warning=min(corners)
        if name=='hard' and edge=='fall': hard_high=max(corners)
t=[]
for R,C,V,I,V0,VT in product((330e3*.9875,330e3*1.0125),(35e-6,52e-6),(4.65,5.25),(-.30e-6,.30e-6),(0,.9),(2.474,2.526)):
    target=V+I*R;t.append(-R*C*log((target-VT)/(target-V0)))
print(f'warning to timer clear: {min(t):.2f} .. {max(t):.2f} s; minimum warning-to-hard at 40 mV/s = {(warning-hard_high)/.04:.2f} s')
assert min(t)>4 and max(t)<(warning-hard_high)/.04
print('breaker timer qualification window:',2.1*1.286/2.5,'..',3.65*1.741/1.2,'s')
V=sqrt(12.25**2+2*.001/.00072)+.20*(.080+.10)+1e-6*.05e6
print(f'1 mJ motor-end peak bound {V:.3f} V');assert V<12.60
for motor in [2,3]:
    # minimum loaded operating voltage at converters just before switch opens
    I=(5.07*8.5+12.25*(motor+.045))/(.85*9.0)+.020
    print(f'worst allocated pack at 9.0 V, Iservo={motor} A: {I:.3f} A');assert I< (9 if motor==2 else 11)
