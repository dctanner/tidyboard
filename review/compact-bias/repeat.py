"""Compare two private end-to-end runs without asserting timestamp/absolute-path byte equality."""
import gzip,hashlib,json,sys
from pathlib import Path
E=Path(__file__).resolve().parent/'evidence';W=Path(sys.argv[1]).resolve();new=W/'evidence';J=lambda p:json.loads(gzip.decompress(p.read_bytes())if p.suffix=='.gz'else p.read_bytes());H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
s,t=[J(e/'summary.json') for e in [E,new]];i,j=[J(e/'private-index.json')for e in [E,new]];assert H(W/'fit1/native-all.step')==j['step']['sha256']==t['private_step_sha256'];assert all(H(Path(v['path']))==v['sha256'] for v in j['views'].values()) and H(Path(j['plate']['path']))==j['plate']['sha256'];assert {f.name:H(f) for f in (W/'cam1/films').iterdir()}==j['fresh_artifact_digests'];assert i['sheets']==j['sheets'] and i['bom_sha256']==j['bom_sha256']
keys='native_sha256 erc drills area assembled_XYZ placed mpns all_pairs solid_boolean_tests unintended_collisions pins physical_nets'.split();assert all(s[n]==t[n] for n in keys)
def graph(e):
    return {row['labels'][0]:set(map(tuple,row['pins'])) for row in J(e/'partition.json.gz')['components']}
assert graph(E)==graph(new)
err=max(abs(s['loads'][cc]['forced_min'][k]-t['loads'][cc]['forced_min'][k]) for cc in s['loads'] for k in s['loads'][cc]['forced_min']);assert err<.0001
feederr=max(abs(v-t['feed_W'][den][k])for den,d in s['feed_W'].items()for k,v in d.items());assert feederr<.0001
for e in (E,new):assert not J(e/'process.json')['mismatches'] and not J(e/'lips.json')['common_volumes']
assert [r['overlap_CM5_mm3'] for r in s['cooling']]==[r['overlap_CM5_mm3'] for r in t['cooling']];assert all(s['loads'][cc]['service_DC_screen']==t['loads'][cc]['service_DC_screen']==(float(cc)<.225)for cc in s['loads']);assert t['boost_V']==J(new/'source-corners.json.gz')['actual_source_model'];print(json.dumps(dict(stage='second independently generated selected native CAM, actual assembly, three views, hot/fit/cool/plug/partition checks, no release',board_sha256=s['native_sha256'],native_copy_SHA=H(W/'src/hardware/compact-bias/tidyboard.kicad_pcb'),repeated_Cu_pin_graph_identical=True,unchanged_keys=keys,max_loaded_minimum_difference_V=err,max_feed_sheet_W_difference=feederr,private_index=str(new/'private-index.json'),private_index_sha256=H(new/'private-index.json'),inspection_plate=j['plate'],film_dir=j['film_directory'],fitted_step=j['step']),indent=2))
