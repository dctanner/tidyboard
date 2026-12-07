"""Lightweight offline cross-board audit. Do not infer device ratings from the model."""
from pathlib import Path
import gzip,hashlib,itertools,json
D=Path(__file__).resolve().parent;E=D/'evidence';R=D.parents[1];J=lambda p:json.loads(gzip.decompress(p.read_bytes())if p.suffix=='.gz'else p.read_bytes());H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
comp=J(E/'common-results.json');sources=J(E/'comparison-inputs.json');summary=J(E/'summary.json');index=J(E/'private-index.json');assert set(comp)=={'base','bay','inc','power','hybrid','selected'} and not summary['release'];assert index['system_materials_sha256']==H(E/'system-materials.csv')==H(R/'review/harness-fuse/bom/system-materials.csv')
for name,d in comp.items():
    new=name=='selected';sha=d['physical_sha256'];assert d['hot_Cu_C']==80
    if name!='hybrid':assert sha==H(R/'hardware'/d['project']/'tidyboard.kicad_pcb')
    if new:assert sha==summary['native_sha256']==index['pcb_sha256'];raw=None
    else:
        raw=sources['common_raw_inputs'][name];assert raw['board_sha256']==sha and len(raw['raw_2xhot_2xfeed'])==4
        for n,z in raw['raw_2xhot_2xfeed'].items():assert z==H(E/'comparison-rows'/n)
    for den,mesh in d['meshes_mm2'].items():
        p=E/('hot-fine.json.gz' if den=='.075' else 'hot-coarse.json.gz') if new else E/'comparison-rows'/(name+'-hot'+den+'.json.gz');data=J(p);assert data['native_sha256']==sha and data['Cu_C']==80 and data['min_foil']==.9 and data['barrel_mm']==.018 and len(data['rows'])==216
        for cc,c in mesh['cases'].items():
            rows=[r for r in data['rows']if r['loaded']and r['CM5_A']==2.95 and r['VCONN1_A']==float(cc)];assert len(rows)==12 and {(r['mode'],tuple(r['flips']))for r in rows}==set(itertools.product(['host','run','pulse'],itertools.product((0,1),repeat=2)));assert all(abs(r['rail_A']-8.50)<1e-4 and r['kcl_A']<2e-5 for r in rows)
            assert c['service_screen']==(new and float(cc)<.225)==(min(c['lower_V'].values())>=4.75 and float(cc)<.225);assert c['forced_trip_possible']==(float(cc)>=.225)
            if new:
                for k,v in c['lower_V'].items():assert abs(min(r['contact_volts_lo'][k] for r in rows)-v)<1e-7
    assert all(d['feed_W_by_mesh_mm2'][q]['run_steady']<comp['base']['feed_W_by_mesh_mm2'][q]['run_steady'] for q in ('.15','.30')) if new else True
b=sources['independent_sibling_replays']['bare'];h=sources['independent_sibling_replays']['hybrid'];assert b['pins']==1075 and b['net_partitions']==325 and b['all_pairs']==32131 and h['fitted_pairs']==34453 and h['gate']['conductive_partitions']==333 and b['native']==comp['selected']['physical_sha256'] and h['native']==comp['hybrid']['physical_sha256'];assert h['nominal_fixture_mate_overlap_mm3']['J530']>30 and not any(h['actual_fixture_other_intersections'])
print('6 exact boards, both meshes, 12 orientations/modes per service point; only packed bias clears both conditional service cases. No hot rating.')
