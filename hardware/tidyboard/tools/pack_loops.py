#!/usr/bin/env python3
"""Join geometry screens to the *same* hot-current cases. All unsourced parasitics
are named maximum qualification allocations, never claimed device guarantees."""
from pathlib import Path
import argparse,json,math
D=Path(__file__).resolve().parents[1]

def evaluate(c,m):
 assert c['board_sha256']==m['native_sha256'] and m['Cu_degC']==c['Cu_temperature_C']==80
 s=c['contract'];sub={(v['start'],v['end']):v['single_path_R80_mohm'] for v in c['subcell_paths']};tr={(v['start'],v['end'],v['layer']):v['R80_mohm'] for v in c['trunks']};th=m['copper_thickness_fraction'];assert th==.8
 common_R=(sub['TP900.1','Q900.3']+sub['Q900.2','TP902.1'])/th+18
 r5=(sub['TP500.1','F500.1']+sub['F500.2','U500.2']+sub['U500.3','TP501.1']+tr['TP902','TP500','B.Cu']+tr['TP901','TP501','F.Cu'])/th
 short12=0
 for n in ('+PACK_RUN','GND'):
    rr=[v['R80_mohm'] for v in m['results'] if v['net']==n];assert len(rr)>=2 and max(rr)/min(rr)<1.15
    short12+=max(rr)
 r12=(tr['TP902','TP510','F.Cu']+tr['TP901','TP511','F.Cu'])/th+short12*1.15 # residual discretization design allowance, NOT an error proof
 cases=[]
 for name,I,i12 in [('steady',s['pack_steady_A'],s['branch12_input_A'][0]),('1s',s['pack_1s_A'],s['branch12_input_A'][1]),('11A fixture headroom',11.,s['branch12_input_A'][1])]:
    # Additive contact/land/fuse/ground-offset allocations must all be checked hot. In particular
    # shared return offsets can include converter OUTPUT currents, not just the two input currents.
    common=I*common_R;five=common+s['branch5_input_A']*(r5+15+6)+25;twelve=common+i12*(r12+6)+25
    cases.append(dict(case=name,common_mV=common,U500_loop_alloc_mV=five,U510_loop_alloc_mV=twelve));assert max(five,twelve)<1000*s['hot_path_drop_max_V']
 upstream=sum(sub[p] for p in [('J201.2','F201.1'),('F201.2','K301.11'),('K301.12','Q301.3'),('Q301.2','J301.1'),('J301.2','Q202.3'),('Q202.2','Q201.2'),('Q201.3','R201.2'),('R201.1','J201.1')]);upstream+=tr['J301','TP900','B.Cu']+tr['J301.2','TP901','F.Cu']
 return {'native_sha256':c['board_sha256'],'conditional_not_qualified':True,'common_Q900_plus_copper_mohm':common_R,'U500_branch_trace_only_mohm':r5,'U510_branch_including_mesh_with_15pct_allowance_mohm':r12,'additional_limits':{'F500_hot_including_ends_mohm':15,'each_branch_residual_via_land_mohm':6,'shared_return_and_sense_offset_mV':25,'Q900_hot_mohm':18},'cases':cases,'source_to_sense_single_copper_chain_mohm_80pct_thickness':upstream/th,'source_to_sense_loop_drop_excluding_devices_pack_harness_V_repeating_peak':s['pack_1s_A']*upstream/th/1000,'source_to_sense_loop_copper_loss_W_repeating_rms':s['pack_repeating_rms_A']**2*upstream/th/1000}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--checks',type=Path,default=D/'checks');a=p.parse_args();print(json.dumps(evaluate(*[json.loads((a.checks/f).read_text()) for f in ['compact-power.json','pack-mesh.json']]),indent=2))
