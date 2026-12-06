"""Continuous-time electrical demand, NOT measured servo dynamics. Piecewise-affine constrained load incl both ramp shoulders and one event per 11.035s. A blocked-wheel case is explicitly outside it."""
import math,json,hashlib
from pathlib import Path
from native_power import loads
P=11.035;duration=.925;delay=.020;slope=.85;out={}
for name,core,host,base,top in [('mobile',3.590,.850,2.38,2.75),('usb',3.359,3.561,1.28,1.65)]:
 ramp=(top-base)/slope;points=[(0,base),(delay,base),(delay+ramp,top),(duration-ramp,top),(duration,base),(P,base)];assert all(a<c for (a,b),(c,d) in zip(points,points[1:]));line=[(t,loads(host,core,i)['J201_A'])for t,i in points];assert (line[2][1]-line[1][1])/ramp<1.32
 # Integral of square of a linear piece, not an average of end powers nor sampled maxima.
 dose=lambda t,a,b:t*(a*a+a*b+b*b)/3;integral=sum(dose(t2-t,i,j)for (t,i),(t2,j)in zip(line,line[1:]));mi=min(i for _,i in line);peak=max(i for _,i in line);assert mi<7<peak<8
 # Any 10s observation excludes P-10 of the period; the whole excluded slice can be at base.
 rms=math.sqrt((integral-(P-10)*mi*mi)/10);assert rms<7;out[name]=dict(motor_A_t_s=points,J201_A_t_s=line,whole_continuous_RMS_A=math.sqrt(integral/P),worst_any_10s_RMS_A=rms,flat_top_ms=1000*(duration-2*ramp-delay))
# Fixture 2x wheels + carried arm: arithmetic scenarios, not bound actual motor laws. Manufacturer lock points are NOT linear predictors of converter-limited fault current.
arm_hold=[.20,.12,.09,.07,.10];cases={
 'drive_higher_estimate':(arm_hold,[.90,.90]),'two_rated_arm_plus_hold':([.90,.90,.15,.10,.35],[.05,.05]),'unloaded_running':([.180]*5,[.240]*2),'two_wheel_nominal_stall_with_hold':(arm_hold,[2.4]*2),'all_arm_rated_wheels_locked':([.9]*5,[2.4]*2),'all_assumed_C018_high_lock_plus_HS_listed_lock':([2.7*1.1]*5,[2.4]*2)}
for key,(arm,wheels) in cases.items():
 m=sum(arm+wheels);out[key]=dict(arm_A=arm,wheels_A=wheels,total_A=m,power_at_12V_W=12*m,within_Mobile_cont_physical=m<=2.50,guaranteed_count_admission=(m<=2.38),motor_VI_not_fault_peak=True)
# Load cancellation with open bleed; rail meter sees +100mA while wheel alone returns 400mA. Remove the consuming arm/branch: no path to pack assumed.
out['single_faults']={'opposed_motor_branches_A':[.5,-.4],'net_at_R930_A':.1,'hidden_return_W_at12V':4.8,'C911_open_bleed_10ms_0p4A_linear_rise_V':.4*.010/.00072,'remote_open_branch': 'without its cap/sink R921 cannot absorb its energy', 'AON_sense_pair_short':'can report a plausible low value; CRC/identity/CNVRF cannot detect it','K301_weld_or_Q900_DS_short':'cleared latch cannot open a welded conductor','two_USB_limit_motor_requested_A':loads(5.205,3.439,2)['J201_A'],'unsafe_9s7_1s8_RMS_A':math.sqrt((9*49+64)/10),'legal_other9s_for8_A_RMS_max':math.sqrt((10*49-64)/9),'outside_slew_after_sample':'6.920 + 0.300 A in 1 ms exceeds 7 A before next paired trigger','loss_of_support':'an immediate electronic veto may drop an arm or release wheels; not a brake'}
B=Path(__file__).resolve().parents[2]/'hardware/mobileclose-verify/tidyboard.kicad_pcb';print(json.dumps(dict(native=hashlib.sha256(B.read_bytes()).hexdigest(),conditional_only=True,results=out),indent=1))
