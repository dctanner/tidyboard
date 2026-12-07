"""Check local DC boxes against audio interface assumptions; reject stale board/DTS, 100k XML, stock-only codec or old PCM example. Not timing/current qualification."""
import hashlib,itertools,json,math,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2];A=R/'review/audio-select/evidence';S=R/'review/audio-system';J=lambda p:json.loads(p.read_bytes());H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sys.path.insert(0,str(S));from pcm import CAP_DBFS,CAP
idle=J(A/'idle.json');rail=J(R/'review/audio-rail/receipt.json');dt=J(S/'evidence/cm5-apply.json');corn=J(S/'evidence/corners.json');h=H(R/'hardware/audio-select/tidyboard.kicad_pcb');assert h==rail['native']==idle['native']==J(A/'repeat.json')['native']==J(S/'evidence/pin-check.json')[-1]['pcb_sha256']
assert H(R/'review/audio-select/FIRST-AUDIT.md')=='40776664044c0ea631b4fdb99cbe3a659c21bb9eb19c587dd71a7d37829374f3';assert dt['dts_source_sha256']==H(S/'tidy-audio.dts') and dt['active_default_pin_owners']['gpio17']==['/voicehat-codec'];dma=dt['dma'];assert dma['tx']['provider']==dma['rx']['provider'] and (dma['tx']['request'],dma['rx']['request'])==(32,31) and len(dt['dma_negative'])==3
assert CAP_DBFS==corn['power_screen']['provisional_all_sample_peak_digital_cap_dBFS']==-25 and CAP==120761879 and corn['power_screen']['speaker_Vpeak_at_cap_screen']<.35
# Bind the actual codec and build/test inputs, not merely its DT compatible.
codec=R/'audio-driver'; codec_inputs={p.name:H(p) for p in sorted(codec.iterdir()) if p.is_file() and p.name not in ('COPYING','README.md')}
results={}
for area,r in rail['results'].items():
 m=[v for k,v in r['mode'].items() if k not in ('control','challenge')];lo=lambda n:min(x['local_min_V'][n] for x in m);hi=lambda n:max(x['local_max_V'][n] for x in m);d={k:v*.001 for k,v in r['logic_ground_abs_mV'].items()};dm=lambda a,b:d[a+':'+b];amp=['U1002.'+i for i in ('3','11','15','17')];ground=max(d.values());bank=sum([8,4.8,3*.76,3]);vr=lo('VREF_land')-.09*bank*.001;vu=hi('VREF_land'); assert abs(bank-18.08)<1e-6 and vu<=3.4651
 assert r['mode']['capture']['A_3V3']==.04974 and r['mode']['overlap']['A_3V3']==.22934 and r['mode']['challenge']['local_min_V']['LDO_IN']<3; assert all(min(r['matched_host_service'][cc]['min_V'].values())>=4.75 for cc in ('0.2','0.211')) and r['matched_host_service']['0.25']['min_V']['cc611']<4.75
 # Return differences already modeled; do not spend the full 50 mV twice. Additive loose bound uses worst of all logic GNDs.
 clk=idle['per_net']['AUD_BCLK'];weak=max(x['selected_hiz_37k_up_adverse_V'] for x in idle['per_net'].values());assert weak+.050<.600 and ground<.050
 clklo=.4+4.5*30e-6+ground;clkhi=vr-.4-4.5*.0009-ground;assert clklo<.6 and clkhi>1.7
 # Resistor weak-up network; retain +3uA, 100ppm/K added to the external shunt heat allowance. Do not use driven VOL for 80mV shutdown.
 rp=750*1.01*1.0065 # ignore the helpful MAX internal pulldown
 vweak=((vu+dm('R1006.2','CM-'))/37000+3e-6)/(1/37000+1/rp)+max(dm('R1006.2',i) for i in amp);assert vweak<.080
 # Bound divider local reference in comparator coordinates, and independently bound SD in comparator coordinates. Use triangle through same amp land for divider GND-to-comparator GND.
 gdiv=dm('R1009.2','U1002.3')+dm('U1005.2','U1002.3');gmic=r['mic_to_comparator_buffer_abs_GND_mV'][0]*.001;gbuf=r['mic_to_comparator_buffer_abs_GND_mV'][1]*.001
 # Independent 1% initial tolerances and opposing 100 ppm/K drift over 65 K.
 rlo=.99*(1-.0065);rhi=1.01*(1+.0065)
 vthlo=lo('reference_divider_supply')*rlo/(rlo+rhi)-gdiv;vthhi=hi('reference_divider_supply')*rhi/(rlo+rhi)+gdiv;vml=lo('mic');vmh=hi('mic');margins=[vthlo-.025-.35*vmh-gmic,.65*vml-gmic-.025-vthhi];assert min(margins)>.24 and lo('LDO_IN')>3.0
 bmargin=min(.3*vml-.1-gbuf,lo('buffer')-.1-.7*vmh-gbuf);assert bmargin>.5
 # Same lumped-C sensitivity as idle.py, now include loaded output/reference/return; excludes waveform, simultaneous switching and actual receiver timing.
 fall=lambda vh,vl,th,tau:math.log((vh-vl)/(th-vl))*tau;rise=lambda vh,vl,th,tau:math.log((vh-vl)/(vh-th))*tau
 tau=(1/(1/(60+4.5)+1/clk['r_minmax_ohm'][1]))*clk['allocated_C_pF_active_isolated'][0]*.001;tc=max(fall(vu+ground,clklo,.6,tau),rise(clkhi,0,1.7,tau)); grx=dm('U1005.2','CM-');rxlo=.06+grx;rxhi=lo('comparator')-.06-grx;assert rxlo<.80 and rxhi>2.;q=idle['readback'];tau=(60+68*1.01*1.0065+4.5)*q['return_C_pF']*.001;tr=max(fall(hi('comparator')+grx,rxlo,.8,tau),rise(rxhi,0,2.,tau));rem=q['pre_RC_bucket_ns']-tc-tr-q['flight_allowance_ns'];assert rem>0
 results[area]=dict(max_signal_ground_abs_mV=1000*ground,weak_SD_MODE_upper_mV=1000*vweak,weak_selected_clock_V=weak,clock_driven_low_high_V=[clklo,clkhi],mic_SD_low_high_margin_V=margins,buffer_output_min_margin_V=bmargin,restored_RX_low_high_V=[rxlo,rxhi],remaining_RX_ns_before_setup_jitter=rem,amp_supply_min_V=min(lo(k) for k in m[0]['local_min_V'] if k.startswith('amp')))
print(json.dumps(dict(native=h,codec_input_sha256=codec_inputs,rail_sha256=H(R/'review/audio-rail/receipt.json'),ordered_DTBO=dt['overlay_sha256'],pcm_example_peak_dBFS=CAP_DBFS,pcm_estimated_peak_V=corn['power_screen']['speaker_Vpeak_at_cap_screen'],results=results,hardware_current_limit=False,verified_analog_silence=False,operating_release=False),indent=2))
