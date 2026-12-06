#!/usr/bin/env python3
"""Quasistatic, total cable current AFTER C911/bleed. No motor model. All arithmetic worst sign."""
import itertools as it,math,json
from pathlib import Path
from design import P
path=Path(__file__).resolve().parent
# Installed region -10..70 C (sensor/precision resistors <=85 C); worst marking, bias and TCR.
steps=[619,48.7,40.2,40.2,252];dR=.001+65*25e-6;gain=20;shunt=.01;RsTol=.001+65*35e-6
ref=[2.5-.006,2.5+.006] # REF3425 initial 0.05%, 6ppm/K box x165K, load/line plus assembly & ageing gate
# Input: 25uV offset + .25uV/K + 10uV/V at 5->3.0 + 120dB CMRR from 12V even to 0 + RVRR at 1.25V.
vos=(25+65*.25+2*10+12+1.25*20)*1e-6
# Output: divider +/-0.1%, 0.01% nonlinearity of 3.6V range, 2mV comp + .2mV PSRR,
# 1.275uA conservative switch network leakage (+20nA comparator screen), at <= 253 ohms Thevenin.
vout=(.001*max(ref)/2+.0001*3.6+.0022+1.295e-6*253+.0005) # incl 0.5mV assembly/task allocation
Gtol=.002+65*2.5e-6
bands=[]
for i,service in enumerate([1.4,2.,2.5,3.]):
 a=sum(steps[:i+1]);b=sum(steps[i+1:]);lim=[]
 for s in [-1,1]:
  r=a*(1+s*dR)/(a*(1+s*dR)+b*(1-s*dR));val=(ref[(s+1)//2]*(r-.5)+s*vout)/((1-s*Gtol)*gain)+s*vos;lim.append(val/(shunt*(1-s*RsTol)))
 bands.append(dict(service=service,estimated_trip_A=lim,margin_A=lim[0]-service,nominal=(2.5*(a/(a+b)-.5)/.2)))
assert all(x['margin_A']>0 for x in bands),bands
p=lambda five,m:(5.25*five+12.25*(m+.045))/(9.70*.85)+.02
rms=lambda a,b:math.sqrt((9*a*a+b*b)/10)
rows=[]
for f,i in [(7,0),(4.5,2)]:
 a=p(f,bands[i]['estimated_trip_A'][1]);b=p(f,bands[i+1]['estimated_trip_A'][1]);rows.append(dict(I5=f,pack_estimated_fault_window_A=[a,b,rms(a,b)],steady_room_A=7-a));assert a<7 and b<8 and rms(a,b)<7 # assumes actual 5V allocations, not nominal trips; pack safeguard remains mandatory
# 1 Hz +/-200ppm (parts room/temperature/life), divider by 11 (power starts at 0, no prompt ticket).
period=[1/(1+.0002),1/(1-.0002)];RC=330e3*100e-9;d=.01+65*.0001;cap=.05+65*.00003+.002
# Node contamination + input leakage screen <=20nA total, VDD >=3.0; RCO source high within 100mV at these low currents.
loR=330e3*(1-d);hiR=330e3*(1+d);tlate0=-loR*100e-9*(1-cap)*math.log(1-(1.5-.008-.0022)/(3.0+.000000020*hiR));tlate1=-hiR*100e-9*(1+cap)*math.log(1-(1.5+.008+.0022)/(3.0-.10-.000000020*hiR));
# Prior 10s low makes residual fast capacitor negligible. Slot watchdog permits no indefinite HIGH if clock freezes; verify board leakage separately.
Rwd=3.9e6;wd_min=-Rwd*(1-d)*.4e-6*(1-cap)*math.log(1-(1.5-.0102)/(3+.000000020*Rwd*(1+d)));wd_max=-Rwd*(1+d)*.4e-6*(1+cap)*math.log(1-(1.5+.0102)/(3-.10-.000000020*Rwd*(1+d)));grant=[min(wd_min,period[0])-tlate1,period[1]+.0003-tlate0];tail=.0012*12.6/1.4;assert grant[0]>.90 and grant[1]+tail+.0005<1 and min(period)*11>10
# U510 slow CC over shunt 1%, conservative 100ppm/K and 65K; U905 specified 750-ohm table (allow local resistor tolerance, interpolation NOT guaranteed).
cc=[.048/(.015*(1+.01+.0065)),.052/(.015*(1-.01-.0065))];assert cc[0]>3.045
Rsw=.05 # screening bound incl temp; see TI RON characteristics, thermal measurement required
r=dict(thresholds=bands,pack=rows,period_s=[11*t for t in period],grant_s=grant,load_reservoir_tail_s=tail,clock_stopped_high_watchdog_s=[wd_min,wd_max],converter_slow_CC_A=cc,breaker_timer_ms=[.95*.998*1.286/2.5,1.05*1.002*1.741/1.2],heat_steady_W={'R960':2.5**2*.01*(1+RsTol),'U905_design_screen':2.545**2*Rsw,'R510':2.545**2*.015*1.0165,'R921_at12V6':12.6**2/326.7},startup_RC_leakage_screen_A=20e-9)
print(json.dumps(r,indent=2))
