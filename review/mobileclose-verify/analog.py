"""Ideal comparator/RC/gate response sensitivity using FITTED nominal values. Excludes shunt failure, MOS SOA, wire inductance, real propagation and controlled-current load tails."""
import sys,re,subprocess,json,hashlib
from pathlib import Path
W=Path(sys.argv[1]);W.mkdir(exist_ok=False);ans=[]
for vin in (10.45,12.6):
 for demand in (7,8,8.8,9.5):
  p=W/f'{vin}-{demand}.cir';sense=(demand-.040)*.25;p.write_text(f'''Joined R935/RC and Q900 turnoff - sensitivity only
Vpack pack 0 {vin}
Vaon aon 0 5
Vref ref 0 2.5
Vsense sense 0 PWL(0 0.60 10m 0.60 10.001m {sense} 180m {sense})
Balert cmd 0 V=V(sense)-2.088
Vlow low 0 .12
Salert a low cmd 0 ideal
R939 aon a 10k
R936 ref threshold 20k
R937 threshold 0 90.9k
R938 threshold a 301k
C935 threshold 0 2.5u
Bdiff diff 0 V=V(sense)-V(threshold)
Benable en 0 V=V(threshold)-V(sense)
S901 pull 0 en 0 ideal
R901 gate pull 1025
R900 pack gate 4817.5
C900eff pack gate .57u
Bvsg vsg 0 V=V(pack)-V(gate)
.model ideal SW(Ron=10 Roff=1e9 Vt=0 Vh=.00001)
.tran 5u 180m
.meas TRAN det MAX V(diff) FROM=10.001m TO=180m
.meas TRAN vfinal FIND V(vsg) AT=170m
.meas TRAN tcross WHEN V(diff)=0 RISE=1
.meas TRAN goff WHEN V(vsg)=.5 FALL=1
.end
''');z=subprocess.run(['ngspice','-b',str(p)],text=True,capture_output=True,check=True);(W/(p.stem+'.log')).write_text(z.stdout+z.stderr);v={k:float(t)for k,t in re.findall(r'(?m)^(det|vfinal|tcross|goff)\s*=\s*([+\-\d.e]+)',z.stdout)};assert (v['det']<0 and v['vfinal']>5 and 'goff' not in v) if demand<=8 else (v['det']>0 and 0<v['goff']-v['tcross']<.012);ans.append(dict(whole_pack_A=demand,vin_V=vin,nominal=v))
print(json.dumps(ans,indent=1))
