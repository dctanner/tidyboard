"""Single governing joined *allocation*, not measured ratings. SI units.
The independent voltage cutoffs implement the operating floor. Do not count
USB/fan/PCIe draw in the six-contact CM5 feed, or forget CM5-sourced 3V3.
"""
from itertools import product
from math import sqrt,log
HARD, WARN, BOT, FB = 33200.,37400.,10000.,332000.
VIN,ETA,V5,V12=9.70,.85,5.25,12.25
I5,BIAS,BLEED,IMOTOR,IPULSE=8.5,.020,.045,2.,3.
MAX_DROP,SAG=.550,.100
LOAD={'module_SOC_RAM_eMMC_5V_design':2.5,'CM5_sourced_3V3_1V8_reflected_reserve':.45,'J530_VBUS':1.5,'J611_VBUS':1.5,'J530_VCONN_budget':.25,'J611_VCONN_budget':.25,'J102_fan_start_and_run':.35,'J101_PCIe_5V':1.,'HDMI1_5V_through_U11':.055,'local_5V_switch_CC_LED_bias':.10}

def branch5(v=V5,vin=VIN,e=ETA):return v*I5/(vin*e)
def branch12(i,vin=VIN,e=ETA):return V12*(i+BLEED)/(vin*e)
def pack(i,v=V5,vin=VIN,e=ETA):return branch5(v,vin,e)+branch12(i,vin,e)+BIAS

def trips(rt,vo):
    c=[r*(1+a/b+a/f)-v*a/f+i*a for a,b,f,v,r,i in product(*[(x*.9975,x*1.0025) for x in (rt,BOT,FB)],vo,(2.474,2.526),(-20e-9,20e-9))];return [min(c),max(c)]
def worst_leg(I,n,ratio):return I*ratio/(ratio+n-1)

def evaluate(hard=HARD,warn=WARN):
    assert (hard,warn)==(HARD,WARN),'assembled guard not at the ECO floor'
    h,w=[{'fall':trips(t,(4.65,5.25)),'rise':trips(t,(0,.90)),'same_unit_min_hysteresis_V':(4.65-.9)*t*.9975/(FB*1.0025)} for t in (hard,warn)]
    vmin=h['fall'][0]-MAX_DROP-SAG;assert vmin>=VIN
    time=[-R*C*log((V+I*R-VT)/(V+I*R-V0)) for R,C,V,I,V0,VT in product((330e3*.9875,330e3*1.0125),(35e-6,52e-6),(4.65,5.25),(-.30e-6,.30e-6),(0,.90),(2.474,2.526))];window=(w['fall'][0]-h['fall'][1])/.040
    assert min(time)>4 and max(time)<window and w['rise'][1]<12.6
    m=sum([LOAD['module_SOC_RAM_eMMC_5V_design'], LOAD['CM5_sourced_3V3_1V8_reflected_reserve']]);assert (3.3*.4+1.8*.1)/(4.75*.80)<LOAD['CM5_sourced_3V3_1V8_reflected_reserve']
    assert sum(LOAD.values())<=I5
    i,p=pack(IMOTOR),pack(IPULSE);rms=sqrt(.9*i*i+.1*p*p);assert i<9 and rms<9 and p<11
    # Test full matrix, separately independent regulator efficiencies. Unity is the electrical upper efficiency limit.
    line=[]
    for vin,motor in product((VIN,12.66),(IMOTOR,IPULSE)):
        currents=[(v*I5/e1+vo*(motor+BLEED)/e2)/vin+BIAS for v,vo,e1,e2 in product((4.75,V5),(11.75,V12),(ETA,1.),(ETA,1.))];line.append(dict(Vin_both=vin,motor_A=motor,min_A=min(currents),max_A=max(currents)))
    loss5=V5*I5*(1/ETA-1);loss12=V12*(IMOTOR+BLEED)*(1/ETA-1);loss12pulse=V12*(IPULSE+BLEED)*(1/ETA-1)
    # Independent example stress; 90mR is LLCR limit, not a known lower resistance or 2:1 guarantee.
    return {'allocation_not_measurement':True,'5V_rail_loads_A':LOAD,'unassigned_within_8p5A':I5-sum(LOAD.values()),'CM5_feed_A':m,'V5_max_V':V5,'I5_max_A':I5,'converter_terminal_floor_V':VIN,'minimum_efficiency_each':ETA,'V12_max_V':V12,'motor_bias_A':BLEED,'hard_V':h,'warning_V':w,'hard_fall_min_minus_path_sag_V':vmin,'hot_path_drop_max_V':MAX_DROP,'additional_cut_delay_sag_max_V':SAG,'time_s':[min(time),max(time)],'warning_to_hard_min_s_at_40mV_s':window,'must_halt_in_s':4,'pack_steady_A':i,'pack_1s_A':p,'pack_repeating_rms_A':rms,'output_headroom_to_9A_W':(9-BIAS)*VIN*ETA-(V5*I5+V12*(IMOTOR+BLEED)),'branch5_input_A':branch5(),'branch12_input_A':[branch12(x) for x in (IMOTOR,IPULSE)],'line_corner_sweep':line,'legacy_rejected_at_9V_5p19V_A':pack(IMOTOR,5.19,9),'loss_W':{'U500_worst':loss5,'U510_stage_steady':loss12,'U510_stage_pulse':loss12pulse,'U510_stage_max_average_10pct':.9*loss12+.1*loss12pulse,'Q900_resistive_at_18mR_steady':.018*i*i,'Q900_resistive_at_18mR_repeating':.018*rms*rms,'shunt_hot_at_2p06mR_repeating':.00206*rms*rms,'U905_at_hot_45mR_steady':.045*(IMOTOR+BLEED)**2},'CM5_positive_contact_A':{'6_equal_2p5A':2.5/6,'6_equal_max_load':m/6,'5_equal_one_open':m/5,'illustrative_2_to_1_6_healthy':worst_leg(m,6,2),'illustrative_2_to_1_5_healthy':worst_leg(m,5,2),'no_qualified_min_leg_R_one_leg_bound':m},'CM5_return_contact_A':{'pure_module_equal_51':m/51,'illustrative_2_to_1_51_healthy':worst_leg(m,51,2),'illustrative_2_to_1_50_healthy':worst_leg(m,50,2),'no_minimum_R_pure_module':m},'CM5_IO_supply_contacts_A':{'3V3_external_max_A':.4,'3V3_two_equal_A':.2,'3V3_one_open_A':.4,'3V3_2_to_1_A':worst_leg(.4,2,2),'1V8_external_max_A':.1},'series_test_limit_A':.3,'negative_incremental_input_R_ohm_full_load_pulse':VIN/(p-BIAS),'startup_150uF_at_12p66V_J':.5*.000150*12.66**2}
if __name__=='__main__':
    import json;print(json.dumps(evaluate(),indent=2))
