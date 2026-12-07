"""Actual repour under inherited loads, not extra audio load authorized on top."""
from pathlib import Path
import json,gzip,hashlib,sys
W=Path(sys.argv[1]);E=Path('review/lowz-select/evidence');h=hashlib.sha256(Path('hardware/audio-select/tidyboard.kicad_pcb').read_bytes()).hexdigest();rows={};J=lambda f:json.loads(f.read_bytes());base=lambda n:json.load(gzip.open(E/(n+'.json.gz')))
for den in ['.12','.30']:
 hot=J(W/('hot'+den+'.json'));assert hot['native_sha256']==h;loads={}
 for cc in [.2,.211,.25]:
  rr=[r for r in hot['rows'] if r['CM5_A']==2.95 and r['VCONN1_A']==cc and r['loaded']];assert len(rr)==12;loads[cc]={n:min(r['contact_volts_lo'][n] for r in rr) for n in rr[0]['contact_volts_lo']}
 feed,fr=[J(W/(s+den+'.json')) for s in ('feed','fr-loop')];assert feed['board_sha256']==fr['board_sha256']==h;guards={s:{'sum_sheet_loss_W':sum(x['sheet_loss_W'] for x in rr),'max_KCL_A':max(x['max_residual_A'] for x in rr)} for s,rr in feed['case'].items() if s.startswith('guard')};reserv={n:sum(x['actual_drop_mV'][0] for x in rr) for n,rr in fr['case'].items()};therm=('.075' if den=='.12' else '.15');th=J(W/('thermal'+therm+'.json'));assert th['native']==h;tb=base('local-lowz-select'+therm);thermd={k:round(v['K_per_W']-tb['cases'][k]['K_per_W'],5) for k,v in th['cases'].items()};rows[den]=dict(host_worst_V_by_J611_CC_A=loads,calc_216_hot_rows=len(hot['rows']),run_current_guard_copper_only=guards,FR_terminal_sheet_mV_at_test_currents=reserv,local_thermal_spreading_delta_K_per_W_vs_base=thermd,thermal_mesh_mm2=therm)
print(json.dumps(dict(board=h,results=rows,limitations='No extra audio watts in inherited CM5/guard envelope. Copper sheet/barrel-only, no contact or device requalification. Local K/W at clamped radius is not case or junction temp. Do not use stress as an operational rating.'),indent=2))
