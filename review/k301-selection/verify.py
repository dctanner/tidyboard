"""Offline selection binding; --work also checks the local delivery run. No release mode."""
import argparse
import gzip
import hashlib
import json
import subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]; P=HERE/'proof'; H=HERE.parent/'harness-fuse'; T=HERE.parent/'k301-relay/proof'
C='fc8a07c546285d876cad1a3d0f1eba0ed5c3009cfdfbfa03d3549a4eac1c081a'; TE='53d6a03e4efee7a93f5da9067c3271925eff8fcc24d1da25c8d7d4e25617035d'
def read(p):
    return json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def bind_trial(trial, mesh):
    archived=read(P/f'trial-joined{mesh}.json.gz')
    # Compare ALL solved rows, including every individual drop, loss and residual.
    for key in ('board_sha256','stack','area_mm2','barrel_mm','case'):
        if trial[key]!=archived[key]:raise ValueError(f'TE {mesh}: changed private {key}')

def check(w):
    # An engineering README is the only active-tree edit permitted. Check files against the input commit, not just against one another.
    subprocess.run(['git','-C',str(ROOT),'diff','--exit-code','6556828','--','hardware','manufacturing','review/harness-fuse/bom','review/harness-fuse/HARNESS.md',':!hardware/size25-six/README.md'],check=True)
    for line in (P/'SHA256SUMS').read_text().splitlines():
        h,name=line.split('  ',1); assert sha(P/name)==h,name
    assert sha(ROOT/'hardware/size25-six/tidyboard.kicad_pcb')==C
    g=read(P/'gate.json'); pin=read(P/'transfer-pin-film.json'); proc=read(P/'process.json')
    assert C==g['board_sha256']==pin['board_sha256']==proc['board_sha256'] and g['inspection_only'] and not g['release']
    assert (g['copper_layers'],g['numbered_identities'],g['pure_named_islands'],g['erc_warning_identities'])==(6,1054,321,41)
    assert pin['actual_plot_hashes_rechecked'] and pin['registered_films']==len(g['registered_plot_set']) and g['drills']=={'PTH':783,'NPTH':12} and not proc['mismatches']
    assert sorted((a,b) for a,b,*_ in pin['pads'])==sorted([('11','/battery/HARNESS_FUSED_POS')]*2+[('12','/battery/RUN')]*2+[('14','/battery/CHARGE_BAT')]*2+[('A1','/battery/COIL'),('A2','GND')])
    assert not read(T/'attestation.json')['release']; b=read(P/'budget.json'); a=read(T/'area.json'); old,new=b['selected_and_before'],b['quarantined_TE']; assert (old['board_sha256'],new['board_sha256'])==(C,TE)
    assert abs(old['switch_group_mm2']-new['switch_group_mm2']-a['net_site_reduction_mm2'])<1e-7 and not a['all_incl_fill_rect']['area_mm2'] and not a['outline_delta_mm2']
    f=read(P/'free-delta.json'); assert f['board_sha256']==[C,TE] and f['clearance_mm']==.25 and abs(f['top']['net_clear_delta_mm2']-12.2445)<.001 and not f['top']['selected_vs_control_delta_mm2'] and not f['through']['net_clear_delta_mm2'] and f['top']['largest_newly_clear_0p25_grid_rectangle']['mm2']==5.25
    v=read(P/'views.json'); assert len(v['views'])==6
    for camera in ('carrier','interlock'):
        rows=[row for row in v['views'] if row['camera']==camera]; assert [r['state'] for r in rows]==['before','trial','selected'] and len({(r['side'],r['rotate'],r['zoom'],r['pivot_cm']) for r in rows})==1
        assert [r['board_sha256'] for r in rows]==[C,TE,C] and all(r['fitted']==247 for r in rows) and len({r['CM5_model_sha256'] for r in rows})==1
        assert rows[0]['K301_model_sha256']==rows[2]['K301_model_sha256']!=rows[1]['K301_model_sha256'] and rows[1]['K301_model_sha256']==read(T/'overlay.json')['te_step']
        assert [r['bom_sha256'] for r in rows]==[sha(H/'bom/bom-per-ref.csv'),sha(T/'bom-per-ref.csv'),sha(H/'bom/bom-per-ref.csv')]
    c,te=[read(P/n) for n in ('selected-power.json','trial-power.json')]; assert c==read(H/'proof/power-summary.json') and (c['board_sha256'],te['board_sha256'])==(C,TE)
    for z in (c,te):
        assert z['barrel_assumption_mm']==.018 and not z['release']; ports=z['ports_.075']['host_only']; assert min(ports['J530_V'],ports['J611_V'])>4.75>max(ports['VCONN0_V'],ports['VCONN1_V'])
    assert all(te['pack_branch_only_W_.15'][m]>c['pack_branch_only_W_.15'][m] for m in c['pack_branch_only_W_.15'])
    for mesh in ('.15','.30'):
        solved=read(P/f'trial-joined{mesh}.json.gz'); assert solved['board_sha256']==TE and solved['barrel_mm']==.018
        for mode,rows in solved['case'].items():
            assert abs(sum(r['sheet_loss_W'] for r in rows)-te['pack_branch_only_W_'+mesh][mode])<1e-8 and all(r['max_residual_A']<.00002 for r in rows)
    result=subprocess.check_output(['python3','-B',str(HERE/'contact_budget.py')]); assert json.loads(result)==read(P/'contact-cases.json')
    if w:
        assert read(w/'cam/gate.json')==g and read(w/'cam/process.json')==proc and read(w/'power/summary.json')==c and read(w/'te/summary.json')==te
        assert {f.name:sha(f) for f in (w/'cam/films').iterdir()}==g['registered_plot_set']
        assert sha(w/'bom/bom-per-ref.csv')==sha(H/'bom/bom-per-ref.csv') and read(w/'area/summary.json')==read(HERE.parent/'space-budget/current/summary.json')
        assert all(sha(w/'views'/r['file'])==r['sha256'] for r in v['views']) and sha(w/'views'/v['plate'])==v['plate_sha256']
        for m in ('.30','.15'):
            ctrl=read(w/f'power/joined_power-{m}.json'); trial=read(w/f'te/joined_power-{m}.json'); assert read(w/f'paired-control-{m}.json')['case']==ctrl['case']; bind_trial(trial,m)
            for mode,rows in trial['case'].items():
                remap={'K301.11':'K301.4','K301.12':'K301.3','K301.14':'K301.5'}
                for u,s in zip(ctrl['case'][mode],rows,strict=True):
                    assert u['net']==s['net'] and [[remap.get(i,i),remap.get(j,j),a] for i,j,a in u['branches']]==s['branches'] and s['max_residual_A']<.00002
    print('PASS: retained original CAD/BOM; signed throws and fresh CAM, common two-mesh hot comparison; 6 matched fitted views. Both candidates quarantined. No outline credit; NOT RELEASED.')
if __name__=='__main__':
    if not __debug__: raise SystemExit('refuse optimized Python')
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--work',type=Path); ap.add_argument('--release',action='store_true'); args=ap.parse_args(); check(args.work)
    if args.release: raise SystemExit('REFUSED: loaded VCONN, contact, harness, source, SOA, thermal, manufacturing, SI and mechanical holds remain.')
