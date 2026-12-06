#!/usr/bin/env python3
"""Static rejection screen; no drive commands, KiCad writes, actual fuse data, or qualification."""
import itertools,json,math
from collections import defaultdict
V=3*4.2*1.007
I=(9,11,2.4)
# Electrical graph, source-to-drain body diode. Each pair has floating common SOURCE.
# X->Y denotes possible conduction given sufficient applied bias, not forced actual current.
ports={'Rin':('Sr','COM'),'Rout':('Sr','RUN'),'Cin':('Sc','COM'),'Cout':('Sc','CHG')}
def graph(r,c,fault=None):
    g=defaultdict(set);g['RUN'].add('PROTECTED') # idealized HEALTHY Q301; prebias reverse blocked
    for name,(s,d) in ports.items():
        g[s].add(d)
        if (r if name[0]=='R' else c) or fault==name:g[d].add(s)
    def reach(a,b):
        seen=set();q=[a]
        while q:
            n=q.pop()
            if n==b:return True
            if n not in seen:q+=list(g[n]);seen.add(n)
        return False
    return {f'{a}->{b}':reach(a,b) for a,b in [('COM','PROTECTED'),('COM','CHG'),('CHG','COM'),('CHG','PROTECTED'),('RUN','COM'),('PROTECTED','COM')]}
# Interlock with both inputs HIGH = LOW/LOW (only with functioning RDT and all bias rails valid).
req=lambda a,b:(a and not b,b and not a)
nominal={};faults=[]
for cmd in ((False,False),(True,False),(False,True),(True,True)):
    r,c=req(*cmd);G=graph(r,c);assert not G['CHG->PROTECTED'] and not G['PROTECTED->COM'];assert G['COM->PROTECTED']==r and G['CHG->COM']==c
    nominal[''.join(str(int(z)) for z in cmd)]={'gate':[int(r),int(c)],'paths':G}
    for f in ports:
        g=graph(r,c,f);added=[k for k in g if g[k] and not G[k]]
        if added:faults.append(dict(cmd=list(map(int,cmd)),DS_short=f,added_paths=added))
assert graph(False,True,'Rin')['CHG->PROTECTED'] and graph(True,False,'Cin')['COM->CHG'] and graph(True,False,'Cout')['CHG->PROTECTED']
# Conditions are explicit; no assumed resistance across a real pack fault and no clearing curve.
res={};I2=.9*I[0]**2+.1*I[1]**2
for voltage,R in [('10_V',.0042),('4p5_V',.0058)]:
    h=1.6*R;res[voltage]=dict(assumed_hot_factor=1.6,pair_mohm=2000*h,drop_V=[round(2*h*i,6) for i in I],watts=[round(2*h*i*i,6) for i in I],period_avg_pair_W=round(2*h*I2,6))
# Coil min/max only at 23 C, +-10% winding, 1% series. Hot drop still unknown.
pcoil=[]
for va,rc,rb in itertools.product((14.25,15.75),(324,396),(81.18,82.82)):
    i=va/(rc+rb);pcoil.append([i,i*i*rc,i*i*rb,va*i]);
# Nominal rectangular site allocation, no clearance or support credit, no double count of copper under body.
areas=dict(four_FETs=4*(6.305*5),two_DWN0036A=2*(9.95+1.85)*12.83,one_DW0016B=(9.3+2)*10.30)
print(json.dumps(dict(envelope=dict(pack_regulation_full_T_V=round(V,5),pack_reg_0_85_C_max_V=12.663,adapter_V=[14.25,15.75],target_A=['9 continuous','11 for 1 s / 10 s','2.4 reverse charge'],repeating_RMS_A=math.sqrt(I2)),resistance_screen=res,cold_bulk_150uF_at_packmax=dict(charge_mC=.15*V,cap_energy_mJ=.075*V**2,ramp_ms_at_1A=.15*V),nominal_command_table=nominal,single_fault_witnesses=faults,dual_gate_stuck_on_graph=graph(True,True),reference_coil_23C_min_max={k:[round(min(z),5),round(max(z),5)] for k,z in zip(['I_A','winding_W','series_W','adapter_W'],zip(*pcoil))},seven_power_packages_nominal_rectangular_allocation_mm2=areas,seven_package_subtotal_mm2=round(sum(areas.values()),4),SOA_counterexample='12.69 V × 11 A × 1 ms = 139.6 mJ in ONE partially-on FET for a hypothetical short/slow transition. Above ~5 A 1-ms graphical envelope at this VDS; not an estimate of pack fault current.',unresolved_actual_HF1={'part':None,'clearing_time_max':None,'clearing_I2t_max':None,'fault_current_bounds':None,'result':'HOLD'},decision='Reject these K301 replacements; do not lay out a bridge. No claimed placement or outline reduction.'),indent=2))
