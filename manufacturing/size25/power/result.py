"""Summarize two meshes, governing independent host screen, shared returns and KCL. Never a release gate."""
import sys,json,hashlib
from pathlib import Path
b,w=map(Path,sys.argv[1:3]);sha=hashlib.sha256(b.read_bytes()).hexdigest();out={};blocked=False
for m in ['.15','.075']:
    j=json.loads((w/f'shared_ground-{m}.json').read_text());assert len(j['rows'])==16 and j['board_sha256']==sha and all('refusal' not in r and r['KCL_max_residual_A']<.00002 for r in j['rows']);modes={}
    for mode in ('host_only','normal','pulse','5A_CM5_pulse_stress_not_rating'):
        rs=[r for r in j['rows'] if r['mode']==mode];assert len(rs)==4;modes[mode]={k:min(r[k] for r in rs) for k in ('J530_V','J611_V','CM5_V','VCONN0_V','VCONN1_V')};modes[mode]['max_solved_positive_CM5_pin_A']=max(r['CM5_mated_contact_current_assumed_equal_90mohm']['+5V']['max_A'] for r in rs)
    out['ports_'+m]=modes;blocked|=any(modes['host_only'][k]<4.75 for k in ('J530_V','J611_V'))
for m in ['.30','.15']:
    j=json.loads((w/f'joined_power-{m}.json').read_text());assert j['board_sha256']==sha and set(j['case'])=={'run_steady','run_1s','charge_only'};totals={}
    for mode,rs in j['case'].items():
        assert all('refusal' not in r and r['max_residual_A']<.00002 for r in rs);totals[mode]=sum(r['sheet_loss_W'] for r in rs)
    out['pack_branch_only_W_'+m]=totals
out.update(board_sha256=sha,barrel_assumption_mm=j['barrel_mm'],stack=j['stack'],modeled_VBUS_below_4p75=blocked,release=False,notes='Check mesh convergence and margins on each branch, each contact and both USB flips manually. Sink VA, plating, heatsink and contact budgets are not guaranteed. Excludes real FET/connector/converter/fuse/plug wire dissipation, airflow and cell temperatures; no claim of allowable current or thermal rating.')
(w/'summary.json').write_text(json.dumps(out,indent=2)+'\n'); print(json.dumps(out,indent=2));sys.exit(blocked)
