"""Interval proof for the inspection release gate, not a WCET/pack/actuator measurement. Uses rational units."""
from fractions import Fraction as F
from itertools import product
from math import ceil
from pathlib import Path
import json,re
FW=Path(__file__).resolve().parent/'fw'
def macro(name):
 text=(FW/'contract.h').read_text()+'\n'+(FW/'governor.h').read_text();return int(re.search(r'^#define '+name+r' (\d+)',text,re.M)[1])
ppm=F(500,1000000); mhz=16_000_000; t_min=F(5)/(1+ppm);t_max=F(5)/(1-ppm);twbr=macro('SOURCE_TWBR'); scl_min=mhz*(1-ppm)/(16+2*twbr);scl_max=mhz*(1+ppm)/(16+2*twbr);age=F(macro('SOURCE_AGE_TICKS'),2000)/(1-ppm)
# Worst case: grant from earlier shunt in previous frame, failed next transaction/frozen clock, delayed compliance.
# Last reference register is not an instantaneous load snapshot: use pairwise excursion from conversion average.
# Conservative extra phase frame BEFORE the two watchdog periods and cable/pack-effective isolation.
h=age+t_max+2*25+5
reserve=macro('FIVE_DYNAMIC_MA');slew=macro('FIVE_SLEW_UA_PER_MS');ripple=macro('FIVE_RIPPLE_UA');drift=h*slew+ripple
assert twbr>=13 and scl_max<400000 and F(1_000_000,2)/scl_max>=F(13,10)
assert age<F(3,2) and h<62 and drift<=reserve*1000 and macro('FUTURE_FRAMES')*t_min>=h
# 2 writes, 2*(2-byte DIAG, 3-byte shunt, 3-byte VBUS, 2-byte ADC_CONFIG). Repeated START addr-read costs a byte.
scl_edges=2*(36+45+54+54+45);wire=1000*scl_edges/scl_min;assert wire<age
peak=macro('PEAK');spacing=macro('SPACING');burst=peak*t_max+t_max+2*25+5;assert burst<=1000
start_min=spacing*t_min-t_max;assert start_min>=10000
# ADC current input denoted integrated effective true current mA; partial-frame waveforms bounded by matching receipt.
def lane_upper(read):return ceil((max(0,ceil(read))+macro('FIVE_ZERO_MA'))*10000/F(macro('FIVE_GAIN_DEN')))+reserve
cases=[]
for true,cap in [((3590,850),4500),((3359,3561),7000),((3600,960),4500),((3460,3620),7000)]:
 results=[]
 for a,b in product((-1,1),repeat=2):
  read=[F(i)*(1+s*F(45,10000))+s*2 for i,s in zip(true,(a,b))];hi=sum(map(lane_upper,read));results.append(hi)
  # Affine envelope monotonically rises; check start, next scheduled conversion, two missed WD, and its exact endpoint.
  for t in (F(0),t_min,t_max,age+2*t_max,h):
   live=sum(true)+2*(t*slew+ripple)/1000
   assert hi>=live and (hi>cap or live<=cap)
 cases.append(dict(true_mA=true,highsign_indicated_upper_mA=max(results),lowsign_upper_mA=min(results),all_corners_and_times_grant=max(results)<=cap))
assert cases[0]['all_corners_and_times_grant'] and cases[1]['all_corners_and_times_grant'] and cases[2]['lowsign_upper_mA']>4500 and cases[3]['lowsign_upper_mA']>7000
# Without slew there are two different physical trajectories with identical samples before t=1ms; a checkbox cannot exclude a hot-plug.
assert sum(map(lane_upper,(3359,3561)))<=7000 and 3359+3561+300>7000
if __name__=='__main__':print(json.dumps(dict(SCL_min_Hz=float(scl_min),SCL_max_Hz=float(scl_max),half_period_min_us=float(F(1_000_000,2)/scl_max),wire_clocks=scl_edges,ideal_wire_at_minclock_ms=float(wire),age_hard_bound_ms=float(age),time_left_for_all_non_wire_ms=float(age-wire),unobserved_horizon_ms=float(h),excursion_including_pairwise_ripple_uA=float(drift),per_rail_dynamic_mA=reserve,worst_normal_peak_ms=float(peak*t_max+t_max+5),assumed_clock_stall_peak_ms=float(burst),min_actuated_start_spacing_ms=float(start_min),cases=cases,unlicensed_hotplug_counterexample='6920mA sample passes, +300mA at 1ms gives 7220mA before next observation',release='no measured proof rows; default electrically blocked'),indent=2))
