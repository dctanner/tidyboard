"""Verify immutable inspection article and report P0 rejection. --release must never succeed. No hardware I/O."""
import argparse,collections,csv,gzip,hashlib,io,json,sys,tarfile
from pathlib import Path
D=Path(__file__).resolve().parent;R=D.parents[1];E=D/'evidence';C='fa7f273dc6940f2e8827688e382cad4e72c66bd0074ef9ad4ed607f28aafb8bf';B='fc8a07c546285d876cad1a3d0f1eba0ed5c3009cfdfbfa03d3549a4eac1c081a';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def read(name):
 p=E/name;return json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
def main():
 assert __debug__,'refuse optimized Python';args=argparse.ArgumentParser();args.add_argument('--release',action='store_true');args.add_argument('--private-views',type=Path);a=args.parse_args()
 for line in (D/'SHA256SUMS').read_text().splitlines():
  expected,name=line.split('  ',1);assert sha(R/name)==expected,name
 assert sha(R/'hardware/mobile7-candidate/tidyboard.kicad_pcb')==C and sha(R/'hardware/size25-six/tidyboard.kicad_pcb')==B
 for n in ['baseline-drc','saved','refill']:
  j=read(n+'.json');assert not any(j[k] for k in ('schematic_parity','unconnected_items','violations'))
 def issues(j):return collections.Counter((s['path'],v['type'],v['severity'],v['description'],tuple(sorted((i['description'],i['pos']['x'],i['pos']['y']) for i in v['items']))) for s in j['sheets'] for v in s['violations'])
 # Generated invisible power-flag pin UUIDs can differ; compare exact warning classes, endpoints and coordinates.
 er=issues(read('erc.json.gz'));assert er==issues(read('baseline-erc.json.gz')) and sum(er.values())==41
 rec=read('convergence.json');assert rec['source_sha256']==C and rec['saved_equals_refill1'] and rec['refill1_equals_refill2']
 pins={(x['assembled_ref'],x['pad']):x['assembled_pcb_net'] for x in csv.DictReader(io.StringIO(gzip.decompress((E/'pins.csv.gz').read_bytes()).decode()))};p=read('partitions.json.gz');assert not p['padless_or_mislabelled_routes'];seen={};nets=set()
 for row in p['components']:
  assert len(row['labels'])==1;n=row['labels'][0];assert n not in nets;nets.add(n)
  for key in row['pins']:k=tuple(key);assert k not in seen;seen[k]=n
 assert seen==pins and len(pins)==1400 and len(nets)==389
 with tarfile.open(E/'inspection-films.tgz') as t:
  files={Path(m.name).name:hashlib.sha256(t.extractfile(m).read()).hexdigest() for m in t if m.isfile()};assert files==p['film_sha256']
 reg=read('register.json.gz');assert reg['board_sha256']==C and abs(reg['outline']['exact_CAM_arc_integral_mm2']-11218.725)<.001
 for mesh in ('.15','.075'):
  h=read('ports'+mesh+'.json.gz');assert h['board_sha256']==C and len(h['rows'])==48
  assert all(v['KCL_max_residual_A']<2e-5 for v in h['rows']);rows=[v for v in h['rows'] if v['mode']=='usb7' and v['phase']=='host_only'];assert len(rows)==4 and all(max(v[k] for k in ('J530_V','J611_V','VCONN0_V','VCONN1_V','CM5_V'))<4.75 for v in rows)
 for mesh in ('.30','.15'):
  h=read('paths'+mesh+'.json');assert h['board_sha256']==C and all(z['kcl_A']<2e-5 for z in h['case'].values())
 trade=json.loads((D/'shared-trade.json').read_text());u=trade['paired_minimum_across_12_same_load_and_return_cases']['.075']['usb7'];assert 572<u['lost_mV']['J530_V']<574 and 620<u['lost_mV']['J611_V']<622 and u['uncut']['VCONN1_V']<4.75;assert trade['shared_architecture_unrouted']['total_fit']==311
 m=json.loads((D/'views/manifest.json').read_text());assert m['board_sha256']==C and len(m['models'])==339 and 'MODULE1' in m['models'] and 'J301' not in m['models']
 if a.private_views:
  for v in m['views']:assert sha(a.private_views/v['image'])==v['sha256']
 c=json.loads((D/'cost.json').read_text());assert c['board_sha256']==C and c['candidate']['placements']==338 and c['baseline']['placements']==246
 print('PASS inspection binding only: 1400 pins / 389 named islands; zero opens/shorts. Inherited 41 ERC warnings. P0 FAIL: loaded VBUS/VCONN/CM5. No qualified motion, charge, or release.')
 if a.release:raise SystemExit('REFUSED: physical support/arbiter, hot voltage, heat, contact and fuse coordination not qualified.')
if __name__=='__main__':main()
