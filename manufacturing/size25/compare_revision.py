"""Join NEW same-electrical-revision outputs. This comparator cannot approve a design or put a price on it.
Missing/mismatched artifacts are a hard refusal; no recoding a six-layer receipt as eight.
"""
import sys,json,hashlib,math
from pathlib import Path
from fabstack import require,native,sha,files
from population import HARNESS
D=Path(__file__).resolve().parent

def compare(board,work,model,power):
    rd=lambda p:json.loads(p.read_text());g=rd(work/'gate.json');r=rd(work/'register.json');f=rd(model/'populated-panel.json');m=rd(model/'coverage.json');mc=rd(model/'fresh-fab/gate.json');h=rd(power/'summary.json');rev=sha(board);s=native(board)
    require(rev==g['board_sha256']==r['board_sha256']==mc['board_sha256']==m['board_sha256']==f['board_sha256']==h['board_sha256'],'board/model/power SHA differs');require(mc['stack']==g['stack']==h['stack']==m['fab_stack']==s['name'] and g['copper_layers']==mc['copper_layers']==len(files(work/'films',len(s['layers']))),'stack count/receipt');require(g['registered_plot_set']==r['films_sha256']=={p.name:sha(p) for p in (work/'films').iterdir()},'fresh X2 receipt changed');require(m['fab_gate_sha256']==sha(model/'fresh-fab/gate.json') and not m['unresolved'] and m['count']==(247 if rev==HARNESS else 248) and sha(model/'native-all.step')==f['model_sha256'],'incomplete or mixed model proof');require(h['barrel_assumption_mm']==.018 and h['host_margin_regression_vs_exact95'] is False and h['modeled_VBUS_below_4p75'] is False,'weak VBUS regression or unmatched hot model')
    require(f['fitted_containment_screen_pass'] and not f['new_overhang_vs_exact95_mm2_regressions'] and not f['installed_minus_dielectric_bbox_increase_vs_exact95'],'installed projection regressions');require((g['pure_named_islands'],g['numbered_identities'])==((321,1054) if rev==HARNESS else (322,1056)) and g['erc_warning_identities']==41 and g['native_pcb_and_xml_pin_agreement'],'incomplete nominal circuitry')
    if len(s['layers'])==8:require(g['size_eligible_8L'] and f['bbox_mm2']<=7125 and f['actual_dielectric_mm2']<=7120.967 and r['outline']['exact_CAM_arc_integral_mm2']<=7120.967,'above 8L threshold')
    require(f['bbox_mm2']==r['outline']['bbox_mm2'] and abs(f['actual_dielectric_mm2']-r['outline']['dielectric_mm2'])<1e-7,'panel dimensions mismatch');return dict(board_sha256=rev,stack=s['name'],bbox_mm2=f['bbox_mm2'],dielectric_mm2=f['actual_dielectric_mm2'],installed_xyz_mm=f['installed_xyz_mm'],service_xyz_mm=f['service_xyz_mm'],counts=[z['actual_grid_count'] for z in f['achieved_panel_grids']],panels={q:[math.ceil(q/z['actual_grid_count']) for z in f['achieved_panel_grids']] for q in (5,25,100)},hot_minima=h['ports_.075']['host_only'],pack_copper_W=h['pack_branch_only_W_.15'],delta_price=None,known_good_functional_units=None,release=False,disposition='Matched nominal evidence only; manual support, SI/coupon, VCONN, CM contact, actual thermal, manufacturing, rights and safety gates remain.')
if __name__=='__main__':
    if len(sys.argv)!=5:sys.exit('usage: compare_revision.py PCB NEW_GATE_DIR NEW_MODEL_DIR NEW_18um_POWER_DIR')
    print(json.dumps(compare(*map(Path,sys.argv[1:])),indent=2))
