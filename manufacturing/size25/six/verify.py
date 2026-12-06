"""Verify committed engineering evidence. No claim of fabrication or powered safety.
`--release` deliberately exits nonzero; `--private` additionally checks private pixels.
"""
import csv,gzip,hashlib,json,sys,tarfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];R=ROOT/'review/size25-six';S=ROOT/'review/exact95';H=ROOT/'hardware/size25-six';B=H/'tidyboard.kicad_pcb';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();load=lambda p:json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes());digest=sha(B);assert digest=='bdc0f75fa925b3d7b47888159d302c8653aaaf6d8ecff21a1de598cf059ae4af';N=R/'native';M=R/'models';D=R/'design';sys.path.insert(0,str(ROOT/'manufacturing/assembly'));from audit import erc
for n in ['saved','refill']:
 j=load(N/(n+'.json'));assert j['kicad_version']=='10.0.8' and all(not j[k] for k in ('violations','unconnected_items','schematic_parity'))
e=erc(load(N/'erc.json.gz'));assert e==erc(load(S/'native/erc.json.gz')) and sum(e.values())==41 and all(k[2]=='warning'for k in e)
pins={(r['assembled_ref'],r['pad']):r['assembled_pcb_net']for r in csv.DictReader((ROOT/'hardware/tidyboard/checks/all-pins.csv').open())};j=load(N/'partitions.json.gz');seen={};
for c in j['components']:
 assert len(c['labels'])==1
 for p in c['pins']:
  k=tuple(p);assert k not in seen;seen[k]=c['labels'][0]
assert len(j['components'])==len(set(seen.values()))==322 and seen==pins and len(pins)==1056
with tarfile.open(R/'cam/inspection-only.tgz') as t:films={Path(m.name).name:hashlib.sha256(t.extractfile(m).read()).hexdigest() for m in t if m.isfile()}
assert len(films)==16 and films==j['film_sha256'];assert len([n for n in films if Path(n).suffix in {'.gtl','.g1','.g2','.g3','.g4','.gbl'}])==6
f=load(N/'features.json.gz');q=load(N/'process.json');assert not f['issues'] and len(load(N/'holes.json.gz'))==f['registered_drills']==q['registered_drills']==791 and q['board_sha256']==digest and not q['mismatches'];assert q['unique_in_land_by_kind']=={'via':236,'PTH':6} and sum(r['count'] for r in q['stencil'].values())==999 and not any(r['below_0p66'] for r in q['stencil'].values());assert not load(N/'fit.json')['objections']
g=load(R/'power/geometry.json');assert g['board_sha256']==digest and g['layers']==6 and g['round_arcs']==4 and g['native_edges']==8 and g['stack_signature']==load(S/'native/geometry.json')['exact']['stack_signature'];j=load(N/'panel.json')[0];assert j['sha256']==digest and abs(j['actual_area_mm2']-9045.41271430582)<1e-7 and abs(j['actual_box_mm'][0]*j['actual_box_mm'][1]-9050.79)<1e-7
for mesh in ('.075','.30'):
 j=load(R/'power'/('host-'+mesh+'.json'));assert j['board_sha256']==digest and len(j['rows'])==16;hot=j['rows'][:4];assert min(min(q['J530_V'],q['J611_V'])for q in hot)>4.75 and min(q['VCONN1_V']for q in hot)<4.65
for n in ('pack-.15','pack-.30'):
 j=load(R/'power'/(n+'.json'));assert j['board_sha256']==digest and not any('refusal' in r for rows in j['case'].values() for r in rows)
for n in ('coupled-.15','coupled-.075'):
 j=load(R/'power'/(n+'.json'));assert j['board_sha256']==digest and not any(r.get('refusal')for r in j['rows'])
assert all(abs(q['length_proxy_skew_mm'])<=.03 for q in load(N/'paths.json')if q['channel'].startswith('HDMI0_'));assert load(D/'returns.json')['board_sha256']==load(D/'thermal.json')['board_sha256']==digest
cov=load(M/'coverage.json');native=load(M/'native-proof.json');surface=load(M/'surface-proof.json');imgs=load(M/'images.json');assert cov['board_sha256']==native['board_sha256']==imgs['board_sha256']==digest and cov['count']==native['occurrences']==248 and not cov['unresolved'] and not native['unresolved'];assert surface['pad_witnesses']==1057 and not surface['missing'] and surface['overlay_sha256']==imgs['overlay_sha256']==native['assembled_sha256']==cov['assembled_sha256'];assert cov['bom_sha256']==sha(R/'bom/bom-per-ref.csv')==sha(S/'bom/bom-per-ref.csv');assert len(imgs['views'])==11
inter=load(M/'interference.json');assert inter['board_sha256']==digest and len(inter['positive_common_volumes'])==2 and all(r['mating_interfaces']for r in inter['positive_common_volumes'])and not inter['boolean_failures'];assert load(M/'installed.json')['native_sha256']==digest
fx=load(D/'support-solid-proof.json');assert fx['native_sha256']==digest and fx['case_features']==12 and not fx['common_volumes'] and not fx['boolean_test_failures'] and fx['support_step_sha256']==sha(H/'mechanical/split-case-edge-shoes.step');assert load(D/'fuse-access.json')['board_sha256']==digest
for row in (R/'evidence.sha256').read_text().splitlines():
 a,n=row.split('  ',1);assert sha(ROOT/n)==a,n
if '--private' in sys.argv:
 W=Path(sys.argv[sys.argv.index('--private')+1]);assert sha(W/'assembled.kicad_pcb')==cov['assembled_sha256'];assert all(sha(W/'images'/v['image'])==v['sha256'] for v in imgs['views'])
print('Engineering evidence bound:',digest,'; 6 physical foils, 322/1056, 248 native occurrences, 12 split chassis features. RELEASE HELD.')
if '--release' in sys.argv:raise SystemExit('NO: VCONN, contact/thermal/SI, assembly and connector-load holds are open.')
