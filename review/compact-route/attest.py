"""Read-only check of native project identities, mechanical, matched electrical
cases and compiled-copper proof receipts. Does not replace fresh CAM or FEM.
"""
from pathlib import Path
import csv,gzip,hashlib,json,math,sys
D=Path(__file__).resolve().parent;R=D.parents[1];E=D/'native';H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();J=lambda p:json.loads(gzip.decompress(p.read_bytes()) if p.name.endswith('.gz')else p.read_bytes());S=J(E/'comparison.json');ta=R/'hardware/size25-six';expected={'base':'fc8a07c546285d876cad1a3d0f1eba0ed5c3009cfdfbfa03d3549a4eac1c081a','bay':'495d08ae8bc5ee858ee6e3cd4400dd5c9974f6f3f950bbb17d2bfcf2b38d9c0d','bay-increment':'c7f997439d211895c951c0568baea274f044a4441b1b1dd4c730e4e3a6bd425c'}
assert H(ta/'tidyboard.kicad_pcb')==expected['base'];paths={}
for n,target in expected.items():
 d=E/n;src=J(d/'source-lock.json');b=R/src['board'];assert H(b)==target==src['sha256']==S[n]['board_sha256'];p=b.parent
 for f in [*ta.glob('*.kicad_sch'),ta/'tidyboard.kicad_dru',ta/'tidyboard.kicad_pro']:assert f.read_bytes()==(p/f.name).read_bytes()
 gate=J(d/'cam-gate.json');reg=J(d/'register.json.gz');part=J(d/'partitions.json.gz');assert gate['board_sha256']==reg['board_sha256']==target and gate['registered_plot_set']==reg['films_sha256']==part['film_sha256'] and gate['copper_layers']==6 and len(part['components'])==321 and gate['numbered_identities']==1054
 for u in ['saved','refill']:
  dr=J(d/('drc-'+u+'.json'));assert not any(dr[k]for k in ['violations','schematic_parity','unconnected_items'])
 assert not J(d/'features.json.gz')['issues'] and not J(d/'process.json.gz')['mismatches'];installed=J(d/'installed.json');inter=J(d/'solid-fit.json.gz');nproof=J(d/'native-proof.json');assert nproof['board_sha256']==inter['board_sha256']==installed['board_sha256']==target and nproof['occurrences']==inter['occurrences']==247 and not installed['nonmating_interferences'] and not inter['boolean_failures'];assert nproof['assembled_sha256']==inter['overlay_sha256']==src['model_only_overlay_sha256']
 for f in ['hot-pack','hot-pack-coarse','hot-host','hot-host-coarse','mobile-host','hot-windows','registered-reference']:
  a=J(d/(f+'.json.gz'));assert a.get('sha256',a.get('board_sha256'))==target
 act=J(d/'hot-pack.json.gz');assert set(act['modes'])=={'mobile_steady','mobile_1s','usb_priority_steady','usb_priority_1s','baseline_steady','baseline_1s','charge_only'} and max(r['residual_A']for rows in act['modes'].values()for r in rows)<2e-5
 if n!='base':
  lip=J(d/'lips.json');assert lip['native_sha256']==target and not lip['common_volumes'] and H(p/'mechanical/nominal-backup-lips.step')==lip['backup_STEP_sha256'];assert S[n]['bom_per_ref_sha256']==H(R/'review/harness-fuse/bom/bom-per-ref.csv');assert S[n]['native_chordized_mm2']<S['base']['native_chordized_mm2'] and S[n]['hot_pack']['mobile_steady']['pack_foil_barrel_W']<S['base']['hot_pack']['mobile_steady']['pack_foil_barrel_W'];assert not gate['fit_objections']
 print(n,target,'321 islands, 1054 IDs, 247 CAD occurrences, both drills, matched hot cases')
assert S['bay']['hot_host_min_all']['J611_V']<S['base']['hot_host_min_all']['J611_V'];assert all(S[n]['hot_host_min_all']['VCONN1_V']<4.75 for n in S);print('HOLD: base unchanged. No candidate release or operating rating.')
