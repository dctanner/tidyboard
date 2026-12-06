"""Executable engineering timeline and strict-cap examples. These are acceptance assumptions, not results from hardware. No grant if any qualification is absent."""
import json,math
from metrology import make,observe,G,A
clock=16e6;clockerr=.005;lo=clock*(1-clockerr);hi=clock*(1+clockerr);tus=lambda k:k*8e6/lo
# Use actual EEPROM/commissioned WDT/driver bounds, not the AVR typical watchdog setting. Both omitted by default!
def qualified_caps(amps,mode,slope,gate_us,wd_inhibit_us,qualified):
 if (not qualified or slope is None or gate_us is None or wd_inhibit_us is None or min(slope,gate_us,wd_inhibit_us)<0):return dict(grant=False,reason='unknown physical bound')
 # Worst old decision before CPU stall + qualified independent reset + permission gate; keep the normal one-frame path too. Conservatively allow stall just before next (late) decision.
 stale=tus(10000+8500)+wd_inhibit_us+gate_us; guard=math.ceil(slope*stale)/1e6 # summed absolute per-rail slew in A/s times us gives uA
 fs=[make(0x40,amps[0],1),make(0x41,amps[1],1)];r=observe(fs,mode,'strict');upper=r['upper_A']+guard if 'upper_A' in r else float('inf');return dict(grant=upper<=(4.5 if mode=='mobile' else 7.),actual_A=list(amps),mode=mode,horizon_us=stale,trajectory_guard_A=guard,upper_A=upper)
def result():
 # Bus: 2x 36 trigger writes, 2x 45 early-clear reads, 2x (4x45 + 2x54) ready+cfg0+cfg1+post, shunt+VBUS. Includes ACK bits, not start/stop/stretch or CPU handoff overhead.
 pulses=2*36+2*45+2*(4*45+2*54);fscl=lo/42,hi/42;rc_ns=.8473*2222*130e-3
 normal=tus(18500);bounds={'SCL_kHz_unstretched_at_MCU_divider':[x/1000 for x in fscl],'qualified_clock_error':clockerr,'I2C_pulses':pulses,'time_if_only_SCL_us_at_slowest_clock':1e6*pulses/fscl[0],'weighted_RC_ns_2k2p1pct_130pF':rc_ns,'min_ideal_half_period_us':.5e6/fscl[1],'trigger_pair_max_us':tus(560),'INA_2x540us_at_osc_extremes_us':[1080/1.01,1080/.99],'earliest_ready_check_after_trigger2_STOP_min_us':2400*8e6/hi,'both_ready_seen_by_us_from_frame':tus(4550),'readout_by_us':tus(8140),'commit_by_us':tus(8500),'period_us':[10000*8e6/hi,tus(10000)],'max_age_through_next_frame_commit_us':normal,'conditional_gate_charge_100pF_R47k1pct_AON4p75minus0p1_to4V_us':47470*100e-12*math.log(4.65/(4.65-4))*1e6,'R921_hot330p1pct_C1p3mF_to1V_from12p25_s':333.3*.0013*math.log(12.25)};assert fscl[1]<4e5 and bounds['min_ideal_half_period_us']>1.3 and rc_ns<300 and normal<9300
 rows=[]
 # Example 1 A/s SUM absolute per-rail slope + 40ms independent WDT-to-pin-off MAX + 0.5ms source tail MAX -- entirely conditional, no such approval issued. Most hot attach/fault steps cannot meet this small slope.
 for mode,ok,bad in [('mobile',(3.54,.85),(3.71,.85)),('usb',(3.309,3.561),(3.519,3.561))]:
  a=qualified_caps(ok,mode,1,.5e3,40e3,True);b=qualified_caps(bad,mode,1,.5e3,40e3,True);assert a['grant'] and not b['grant'];rows.extend([a,b]);assert not qualified_caps(ok,mode,1,500,None,True)['grant'];assert not qualified_caps(ok,mode,1,500,40000,False)['grant']
 # Guaranteed service floor vs cap under ALL static measurement corners and this assumed trajectory bound. Per-rail reverse is its own veto, no signed cancellation credit.
 d=rows[0]['trajectory_guard_A'];floors={str(cap):((cap-d)*(1-G)-4*A)/(1+G) for cap in (4.5,7.)};return dict(contract='strict only; lower full-service band is not nominal cap',bounds=bounds,example_conditional_slope_A_s=1,example_conditional_WDT_off_us=40000,example_conditional_gate_us=500,guaranteed_static_load_floor_A_in_example=floors,strict_tests=rows)
if __name__=='__main__':print(json.dumps(result(),indent=2))
