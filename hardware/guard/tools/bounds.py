#!/usr/bin/env python3
"""Actual populated monitor dividers, hysteresis/timing and rail budgets."""
import csv
from pathlib import Path
from math import sqrt
from pack_contract import evaluate
bom={r['Reference' if 'Reference' in r else 'ref']:r for r in csv.DictReader((Path(__file__).resolve().parents[1]/'bom.csv').open())}
def ohm(r):return 1000*float(bom[r]['Value'].split('k')[0])
for r,x in [('R905',10000),('R906',332000),('R908',10000),('R909',332000)]:assert ohm(r)==x
s=evaluate(ohm('R904'),ohm('R907'))
for group in ('hard_V','warning_V'):
 for edge in ('fall','rise'):print(f'{group} {edge}: %.5f .. %.5f V at TP900'%tuple(s[group][edge]))
 print('same-unit minimum hysteresis V',s[group]['same_unit_min_hysteresis_V'])
print('warning to timer clear: %.2f .. %.2f s'%tuple(s['time_s']),'; minimum warning-to-hard s at 40mV/s',s['warning_to_hard_min_s_at_40mV_s'])
print('breaker timer qualification window:',2.1*1.286/2.5,'..',3.65*1.741/1.2,'s')
V=sqrt(12.25**2+2*.001/.00072)+.20*(.080+.10)+1e-6*.05e6
print(f'1 mJ motor-end peak bound {V:.3f} V');assert V<12.60
for k in ('hard_fall_min_minus_path_sag_V','converter_terminal_floor_V','V5_max_V','I5_max_A','pack_steady_A','pack_1s_A','pack_repeating_rms_A','output_headroom_to_9A_W'):print(k,s[k])
