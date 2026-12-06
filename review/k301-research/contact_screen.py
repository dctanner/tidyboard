#!/usr/bin/env python3
"""Offline, fail-closed catalog screen. Exit 2 on --require-release (no physical evidence)."""
import argparse, itertools, json, math
from pathlib import Path

# Dimensions A,V,s,°C. Facts from TE Rev.1013 p1, keyed to A403; do not
# add ambiguous NO-only, AC, time-limited or headline current to these rows.
TE = ('V23086-C1001-A403', '1393280-6')
ROWS = [('NC', 'continuous', 85, 15), ('NO','continuous',85,20)]
STEADY, PEAK, ON, PERIOD, CHARGE = 9., 11., 1., 10., 2.4

def continuous(rows, side, ambient, amps):
    return any(s == side and service == 'continuous' and t >= ambient and i >= amps
               for s, service, t, i in rows)

def coils(rc, tref):
    # This is winding temperature, not permitted ambient! +105C is a
    # sensitivity, not a guaranteed hot winding temperature upper bound.
    def case(v,t,f,b):
        r=rc*f*(1+.00393*(t-tref)); i=v/(r+b); return (i,i*r,i*i*r,i*i*b)
    nominal=[case(v,tref,1,82.) for v in [14.25,15.,15.75]]
    c=[case(v,t,f,82*b) for v,t,f,b in itertools.product([14.25,15.75],[-40,105],[.9,1.1],[.99,1.01])]
    return {'nominal_I_A_Vcoil_V_Pcoil_W_Pballast_W':nominal, 'sensitivity_minmax':list(zip(map(min,zip(*c)),map(max,zip(*c))))}

def estimate():
    irms=math.sqrt((STEADY**2*(PERIOD-ON)+PEAK**2*ON)/PERIOD)
    pack_max=12.60*1.007
    return {'candidate':TE,'catalog_nc_covers_9A_and_11A_at_85C':all(continuous(ROWS,'NC',85,x) for x in [STEADY, PEAK]),
            'catalog_no_covers_2p4A_at_85C':continuous(ROWS,'NO',85,CHARGE),
            'pack_max_regulation_full_range_V':pack_max,'normal_pack_within_TE_13p5V_condition':pack_max<=13.5,
            'rms_A':irms,'contact_sensitivity':[{ 'mOhm':r*1000,
              'NC_steady_mV_W':[1000*STEADY*r,STEADY**2*r], 'NC_pulse_mV_W':[1000*PEAK*r,PEAK**2*r],
              'NC_cycle_avg_W':irms**2*r,'NO_charge_mV_W':[1000*CHARGE*r,CHARGE**2*r]} for r in [.003,.030]],
            'coil_1393280-6':coils(254,23),'coil_control':coils(360,23),
            'inrush_illustration_only':{'C_F':150.e-6, 'deltaV_V':pack_max,'stored_J':.5*150.e-6*pack_max**2,
            'peak_Rloop_floor_for_40A_ohm':pack_max/40},
            'release':False,'holds':['hot and aged four-wire drops and temperature, at both load extremes',
            'bounded make/break waveform, short let-through, inrush and regen, including faults during transfer',
            'BBM gap and isolation including bounce, brownout, wetting, R/TVS faults and welded contacts',
            'HF1/HH1 clearing coordination and hot harness, pack and BMS native variants; independent release gates']}

def self_test():
    # Each would be a false positive if an implementation qualified current by just number.
    for wrong in [('NO','continuous',85,30),('NC','1h',85,30),('NC','AC',85,30),('NC','switch',85,30),('NC','continuous',23,30),('NC','continuous',85,10)]:
        if continuous([wrong],'NC',85,11):raise ValueError(('accepted invalid NC evidence',wrong))
    if not continuous(ROWS,'NC',85,11) or continuous([], 'NC',85,9):raise ValueError('positive/empty controls')
    data=estimate(); assert 9.21 < data['rms_A'] < 9.22 and not data['release']

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--require-release',action='store_true');ap.add_argument('--out',type=Path);args=ap.parse_args();self_test();d=estimate();s=json.dumps(d,indent=2)+'\n'
    if args.out:args.out.write_text(s)
    else:print(s,end='')
    if args.require_release:raise SystemExit(2)
