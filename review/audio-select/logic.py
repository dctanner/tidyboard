"""Offline electrical-contract check on actual KiCad compiler XML. No bus transactions or hardware access."""
from design import *
import itertools,sys,json,math,xml.etree.ElementTree as E
from collections import defaultdict
j=E.parse(sys.argv[1]);nets={(n.get('ref'),n.get('pin')):net.get('name') for net in j.findall('./nets/net') for n in net};
for ref,p in parts.items():
 for pin,net in p['nets'].items():
  if net:assert nets[ref,pin]==(net if net in external else '/Audio/'+net),(ref,pin,nets[ref,pin],net)
for pin,n in [(25,'GPIO17'),(76,'GPIO18'),(13,'GPIO19'),(87,'GPIO20'),(88,'GPIO21')]:assert nets['CN1',str(pin)]==n
assert [nets['J1000',i] for i in ('1','2')]==['/Audio/SPK_N','/Audio/SPK_P'];assert parts['R1000']['dnp'];assert [nets['J105',i] for i in ('6','1','2','3')]==['J105_CLK','J105_WS','J105_RX','J105_TX']
# Use conservative mic rail engineering envelope +/- 2%, encompassing 1% DBV accuracy at <=85 C, +2mV line, and low-load change. No extrapolation below 1.8 V in Table 5.
lo,hi=2.45,2.55;hostmin,hostmax=3.135,3.465;assert 1.8<lo<hi<3.3 and hostmin>=2.5+.5;assert 2.3<lo<hi<2.7
cases=[]
for vm,vh,du,dl in itertools.product([lo,hi],[hostmin,hostmax],[.99,1.01],[.99,1.01]):
 ref=vm*dl/(du+dl);err=.025 # budget incl +/-6.5mV offset at 25C, finite CMRR, typical hysteresis, drift/ground allocation; see qualifications
 cases.append(dict(Vmic=vm,Vprimary=vh,mic_SD_low_margin_to_comparator_V=ref-err-.35*vm,mic_SD_high_margin_to_comparator_V=.65*vm-ref-err,clkin_low_margin_V=.7-.4,clkin_high_margin_V=vh-.4-.01-1.7,mic_clock_low_margin_V=.3*vm-.1,mic_clock_high_margin_V=vm-.1-.7*vm,RP1_low_margin_restored_V=.80-.05-.01,RP1_high_margin_restored_V=vh-.05-.01-2.,mute_if_37k_pullup_V=vh*(750*1.01)/(37000+750*1.01)))
keys=[k for k in cases[0] if 'margin' in k];mins={k:min(q[k] for q in cases) for k in keys};assert min(mins.values())>0;mutemax=max(q['mute_if_37k_pullup_V'] for q in cases);assert mutemax<.08
# 40% half-cycle at 48k*64, mic falling->data 75ns, conservative LVC buffer 10ns and comparator 7ns (20mV overdrive). Remaining bucket includes mux, line/RC, host setup, ground and skew; not board timing qualification.
ap=1e9*.4/(48e3*64)-75-10-7;assert ap>30;P=.25;v=math.sqrt(P*8);Rmin=6.48;eff=.75;fixed=.024;curr=[(v*v/R)/(eff*hostmin)+fixed for R in (8,Rmin)]
print(json.dumps(dict(compiled_pin_identities=len(nets),checked_audio_pad_mappings=sum(len(p['nets']) for p in parts.values()),Vmic_bounds=[lo,hi],minimum_margins=mins,worst_mute_V=mutemax,worst_gpio17_high_bias_mA=hostmax/(750*.99)*1000,pre_layout_launch_to_sample_remaining_ns=ap,output_Vrms=v,screen_added_3V3_A_at_8ohm_and_6p48=curr,existing_0p400A_worksheet_remainder=[.4-i for i in curr],signed_model_assumptions='Worst input logic contrasts from ICS Table 5, TI SN74LVC2G34, TLV755P, TLV3501 and CM5. Positive modeled margins are not tests of actual timing, working voltage, startup or acoustics. Assume 75% overall output efficiency; 24 mA auxiliary allowance (18 mA prior plus 3 mA static pulls/strap and 3 mA provisional switched-capacitance share), not a guaranteed full local or host load; see idle.json and P1 hold; no USB or CM5 budget increase.',pass_offline=True),indent=2))
