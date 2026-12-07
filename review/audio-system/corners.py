#!/usr/bin/env python3
"""Reproducible screens, NOT operating limits or delivery guarantees. See README for assumptions."""
import json, math
from pcm import CAP_DBFS
vmin,vmax=3.3*.95,3.3*1.05
# Preserve incumbent system worksheet (.400 A 3V3, .100 A 1V8), do not consume the independent 600 mA absolute allowance.
P=.25; R=8.; eta=.75; aux=.024 # intentional hot overhead budget, not a measured bound
I=P/(eta*vmin)+aux
N=48000; bclk=64*N
# CM5 low/high holding at its pad, not just a pinctrl request; selected 750 ohm +/-1%, internal 92..108k.
rpd=(750*1.01)*108000/(750*1.01+108000)
a={
 'signal_V':{
  'rail':[vmin,vmax], 'mic_low_max_at_3p135':.35*vmin,'CM5_low_max':.80,'mic_high_min_at_3p135':.65*vmin,'CM5_high_min':2.,
  'direct_low_margin_at_3p135':.8-.35*vmin, 'direct_high_margin_at_3p135':.65*vmin-2,
  'SDMODE_quiet_no_drive_if_3uA_external_leak_sensitivity':3e-6*rpd,'SDMODE_if_37k_pullup_at_3p465':vmax*rpd/(37000+rpd),
  'SDMODE_worst_weakpull_and_extra_3uA_sensitivity':(vmax/37000+3e-6)/(1/37000+1/rpd),
  'SDMODE_driven_high_sink_A_at_3p465_over_742p5_parallel_92k':vmax*(1/(750*.99)+1/92000),
  'SDMODE_required_low_max':.080,'SDMODE_required_high_min':1.5},
 'frame':{'Hz':N,'channels':2,'slot_bits':32,'BCLK_Hz':bclk,'period_ns':1e9/bclk,'earliest_40pct_setup_window_ns':.4e9/bclk,
          'less_mic75ns_only_ns':.4e9/bclk-75,'first_SD_after_sleep_ms':32768e3/bclk},
 'power_screen':{'speaker_R_nom':R,'speaker_test_W':P,'load_rms_V':math.sqrt(P*R),'load_peak_A':math.sqrt(2*P/R),
   'amp_input_ceiling_ASSUMPTIONS':{'efficiency_floor_UNVERIFIED':eta,'electronics_overhead_A_budget_UNVERIFIED':aux},
   'audio_added_3V3_A':I, 'remaining_3V3_A_in_0p4_incumbent_worksheet':.4-I,'remaining_3V3_A_below_CM5_max':.6-I,
   'fixed_1p414Vrms_into_6p48ohm_sensitivity_W':(P*R)/6.48,
   'fixed_1p414Vrms_into_6p48ohm_peak_A':math.sqrt(2*P*R)/6.48,
   'fixed_1p414Vrms_into_6p48ohm_added_3V3_A':P*R/6.48/(eta*vmin)+aux,
   'remaining_3V3_A_at_6p48ohm':.4-P*R/6.48/(eta*vmin)-aux,
   '0p4_plus_audio_3V3_A':.4+I, '5V_input_A_at_4p75V_85pct_PM_conversion_assumed_if_all_fit_old_worksheet':(.4*vmax+.1*1.89)/(.85*4.75),
   'same_if_audio_on_top_A':((.4+I)*vmax+.1*1.89)/(.85*4.75),
   'ideal_BTL_clean_sine_3V135_8ohm_W_before_losses':vmin**2/(2*R),
   'ideal_BTL_clean_sine_3V465_8ohm_W_before_losses':vmax**2/(2*R),
   'full_duty_8ohm_DC_or_clipped_voltage_upper_W_not_signal_rating':vmax**2/R,
   '1W_audio_current_A_sensitivity_not_permitted':1/(eta*vmin)+aux,
   'provisional_all_sample_peak_digital_cap_dBFS':CAP_DBFS,
   'speaker_Vpeak_at_cap_screen':math.sqrt(2)*10**((2.1+9.6+.2+CAP_DBFS)/20)*1.01},
 'holds':['750-ohm shunt screens one weak pullup, not a hung-high driver or arbitrary powered harness','rejected direct interface fails even in Table 5 voltage range; selected U1003/4/5 condition mic rail, clocks and SD, as checked separately in audio-select/logic.py','pending measured rail/current share, transient and acoustic/thermal/EMI qualification; no concurrent service claim']}
assert a['signal_V']['direct_low_margin_at_3p135']<0<a['signal_V']['direct_high_margin_at_3p135']
assert 0<P<=.25 and R==8 and .13<I<.14 and a['power_screen']['same_if_audio_on_top_A']>.45
assert a['signal_V']['SDMODE_worst_weakpull_and_extra_3uA_sensitivity']<.080 and bclk==3072000
assert a['power_screen']['speaker_Vpeak_at_cap_screen']<.35<math.sqrt(2)*10**((2.1+9.6+.2-15)/20)*1.01 # previous -15 dBFS helper too large
print(json.dumps(a,indent=2))
