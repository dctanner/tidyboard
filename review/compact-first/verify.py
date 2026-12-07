"""Read-only selection check. Optional --private rebinds the original disk-backed run.
This audits receipts; use REPLAY.md for a fresh independent CAD/CAM/FEM run.
"""
import argparse, gzip, hashlib, json, math
from pathlib import Path

D=Path(__file__).resolve().parent; R=D.parents[1]; E=D/'evidence'
J=lambda p:json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=argparse.ArgumentParser(description=__doc__); p.add_argument('--private',type=Path); p.add_argument('--release',action='store_true'); args=p.parse_args()
if args.release: p.exit(2,'REFUSED: neither a new selection nor a hardware release. All engineering holds remain.\n')
ledger=D/'inputs.sha256'
for line in ledger.read_text().splitlines():
    value,name=line.split('  ',1); assert H(R/name)==value, name
s=J(E/'comparison.json'); assert s['active']=='base' and s['qualification'] is False and set(s['cases'])=={'base','bay','inc','power'}
views=J(E/'views.json');c=s['cases']; cool=J(E/'cooling.json');assert cool['module_bores']==4 and cool['pocket_to_lid_XY_centroid_error_mm']<1 and len(cool['cases'])==5
for tag,q in c.items():
    name='bay-increment' if tag=='inc' else tag;sha=H(R/q['board']);assert sha==q['sha256']==views['boards'][name]['board_sha256'];assert views['boards'][name]['fitted']==q['fitted']+1 and views['boards'][name]['step_sha256']==q['assembly_step_sha256'];assert all(v['boards'][name]['native']==sha and v['boards'][name]['assembly_step']==q['assembly_step_sha256'] for v in cool['cases'])
    paired=J(E/('fit-'+name+'.json'));assert paired['board_sha256']==sha and paired['step_sha256']==q['assembly_step_sha256'] and paired['occurrences']==q['fitted']+1 and paired['all_component_pairs']==math.comb(q['fitted']+1,2) and paired['boolean_failures']==paired['unintended_collisions']==0 and [r['refs'] for r in paired['only_mating_overlaps']]==[['CN1','MODULE1'],['CN2','MODULE1']]
    ck=q['native_checks'];assert ck['opens']==ck['parity']==ck['saved']==ck['refill']==0 and ck['erc']=={'warning':41};assert ck['drills']['NPTH']==12 and ck['ids']==(1113 if tag=='power' else 1054);assert ck['in_land_process_mismatch']==(54 if tag=='power' else 0)
    assert [p['up'] for p in q['panels']]==[4,12,24]; assert len(views['boards'][name]['views'])==6
    for dens in ('.075','.15'):
        j=J(E/(tag+'-host'+dens+'.json.gz'));assert j['native_sha256']==sha and len(j['rows'])==216
        if dens=='.075':
            for cc,values in q['contact_min_V_by_west_CC_A'].items():
                rows=[r for r in j['rows'] if r['loaded'] and r['CM5_A']==2.95 and r['VCONN1_A']==float(cc)];assert len(rows)==12 and all(min(r['contact_volts_lo'][k] for r in rows)==v for k,v in values.items())
    for dens in ('.15','.30'):
        j=J(E/(tag+'-feed'+dens+'.json.gz'));assert j['board_sha256']==sha and all(math.isclose(v,sum(r['sheet_loss_W']for r in j['case'][i]),rel_tol=1e-12) for i,v in q['pack_feed_W_by_mesh'][dens].items())
    if args.private:
        w=args.private; assert H(w/('fit-'+name+'.json'))==H(E/('fit-'+name+'.json')); d=w/('new-'+tag); assert {p.name:H(p) for p in (d/'films').iterdir()}==ck['registered_films'];assert H(w/('bom-'+tag)/'bom-per-ref.csv')==q['bom_sha256'];assert all(H(w/'fitted'/v['file'])==v['sha256'] for v in views['boards'][name]['views'])
        for stem in ('host.075','host.15','feed.15','feed.30'):
            assert (w/(tag+'-'+stem+'.json')).read_bytes()==gzip.decompress((E/(tag+'-'+stem+'.json.gz')).read_bytes())
    print(name,sha[:12],f"{ck['ids']} pin IDs, {ck['drills']['PTH']}/12 holes, {q['fitted']} + CM5R5, process mismatch count {ck['in_land_process_mismatch']}")
base=c['base']; power=c['power']
for q in (c['bay'],c['inc']):
    assert q['native_dielectric_mm2']<base['native_dielectric_mm2'] and all(x<y for x,y in zip(q['bare_wh_mm'],base['bare_wh_mm'])) and q['pack_feed_W_by_mesh']['.15']['run_steady']<base['pack_feed_W_by_mesh']['.15']['run_steady'] and q['contact_min_V_by_west_CC_A']['0.25']['cc611']<4.75
assert base['contact_min_V_by_west_CC_A']['0.25']['cc611']<4.75 and power['bare_wh_mm']==base['bare_wh_mm'] and power['native_dielectric_mm2']==base['native_dielectric_mm2'] and min(power['contact_min_V_by_west_CC_A']['0.25'].values())>4.75
from cc_corners import result as cc_corners
corrected=cc_corners(); assert corrected==J(E/'cc-divider-corners.json')
# The 250 mA row above is only the counterfactual closed-switch voltage. U22 can trip.
assert not corrected['mesh']['.075']['0.25']['conditional_loaded_lower_screen']
if args.private: assert H(args.private/'fitted/comparison.jpg')==views['plate_sha256'] and H(args.private/'cooling.json')==H(E/'cooling.json')
print('HOLD: no complete, proven smaller-and-better board; retain fc8a07c5 for engineering inspection only.')
