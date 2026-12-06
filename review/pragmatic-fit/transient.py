"""Run ngspice on populated analog threshold and Q900 gate turn-off networks, sustained independent electronic load. Not a semiconductor/SOA or torque simulation."""
from pathlib import Path
import subprocess,re,sys,json
W=Path(sys.argv[1]);W.mkdir(exist_ok=False,parents=True);res=[]
for vin in (10.45,12.6):
 for pack in (7.0,8.25):
    # Nominal analog components except conservative C935 effective 2.50u, C900eff+gate 0.57u, R900 +2.5%, AON rail bypass 40mA.
    text=f'''Compact control RC injection (PAPER ONLY)
Vpack pack 0 {vin}
Vaon5 aon 0 5
Vref ref 0 2.5
Vload sense 0 PWL(0 0.6 10m 0.6 10.001m {(pack-.04)*.25} 300m {(pack-.04)*.25})
Balert cmd 0 V=V(sense)-1.64
Salert alert low cmd 0 ideal
Vlow low 0 .12
R939 aon alert 10k
R936 ref threshold 30.1k
R937 threshold 0 61.9k
R938 threshold alert 301k
C935 threshold 0 2.5u
Btrip delta 0 V=V(sense)-V(threshold)
Bon on 0 V=V(threshold)-V(sense)
S901 pull 0 on 0 ideal
R901 gate pull 1025
R900 pack gate 4817.5
C900plusgate pack gate .57u
Bvsg vsg 0 V=V(pack)-V(gate)
.model ideal SW(Ron=10 Roff=1e9 Vt=0 Vh=.00001)
.tran 5u 300m
.meas TRAN comparator_cross WHEN V(delta)=0 RISE=1
.meas TRAN gate_near_off WHEN V(vsg)=.5 FALL=1
.end
''';p=W/f'{vin}-{pack}.cir';p.write_text(text);run=subprocess.run(['ngspice','-b',str(p)],capture_output=True,text=True,check=True);(W/(p.stem+'.log')).write_text(run.stdout+run.stderr);v={n:float(re.search('(?m)^'+n+r'\s*=\s*([\d.e+-]+)',run.stdout)[1]) for n in ('comparator_cross','gate_near_off')};v.update(Vin=vin,pack_demand_A=pack);assert .010<v['comparator_cross']<.08 and .005 < v['gate_near_off']-v['comparator_cross'] <.011;res.append(v)
print(json.dumps(res,indent=2))
