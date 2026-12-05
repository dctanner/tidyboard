#!/usr/bin/env python3
"""Read-only engineering gate on the frozen combined evidence, not prototype or manufactured impedance approval."""
from pathlib import Path
import collections,csv,gzip,hashlib,json,subprocess,tarfile
D=Path(__file__).resolve().parents[2];S=D/'manufacturing/si'; H=D/'hardware/tidyboard'; C=H/'checks'; F=D/'manufacturing/final'; R=D/'review'
r=lambda p:json.loads(p.read_bytes()); sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest(); pcb=sha(H/'tidyboard.kicad_pcb'); src=r(C/'source.json'); assert src['sha256']==pcb and src['explicit_stackup'] and src['copper_layers']==6
for p in [C/'drc.json.gz',C/'eco/drc-saved.json.gz']:
 v=json.loads(gzip.decompress(p.read_bytes()));assert not any(v[k] for k in ['violations','unconnected_items','schematic_parity'])
base=json.loads(gzip.decompress(subprocess.check_output(['git','-C',D,'show','dbadf3a:hardware/tidyboard/checks/erc.json.gz'])));erc=json.loads(gzip.decompress((C/'erc.json.gz').read_bytes()));norm=lambda j:collections.Counter((s['path'],v['type'],v['severity'],v['description'],tuple(sorted((i['description'],i['pos']['x'],i['pos']['y']) for i in v['items'])))for s in j['sheets']for v in s['violations']);assert norm(erc)==norm(base) and sum(norm(erc).values())==41
assert 'Geometric opens: {}; geometric shorts: {}' in (C/'cam.txt').read_text() and not r(C/'features.json')['issues'];assert r(C/'eco/loads.json')['board_sha256']==r(F/'data/summary.json')['board_sha256']==r(R/'eco/summary.json')['board_sha256']==pcb
assert {v['net'] for v in r(C/'returns.json')['coverage']['g2'].values()}=={'CTX1_P','CTX1_N'};paths=r(S/'paths.json');assert len(paths)==13
for p in paths:
 ch=p['channel'];sk=abs(p['length_proxy_skew_mm']);assert sk<=({'USB2':2.03,'USB30_D':3.28}.get(ch,.10));
rows=list(csv.DictReader((S/'field.csv').open()));assert len(rows)==120
z=lambda fam,limit:[float(r['Zdiff_ohm'])for r in rows if r['family']==fam and abs(float(r['midwidth_bias_mm']))<=limit];service=z('service-new',.015);generic=z('service-new',1);assert 81<=min(service)<=max(service)<=99 and min(generic)<81 and max(generic)>99; assert min(z('J530-L1',.015))<81 and min(z('hdmi-close',.015))<90
with tarfile.open(F/'inspection-only-cam.tar.gz') as t:
 files={p:v for v,p in (l.split('  ',1)for l in (C/'cam.sha256').read_text().splitlines())};assert len(files)==16 and all(hashlib.sha256(t.extractfile(p).read()).hexdigest()==v for p,v in files.items())
imgs={p:v for v,p in (l.split('  ',1)for l in (R/'images.sha256').read_text().splitlines())}; assert len(imgs)==9 and all(sha(R/p)==v for p,v in imgs.items()); fit=r(R/'fitted-paths.json');assert not fit['objections'] and fit['underside']['stack_nominal_mm']==4 and not r(R/'access.json')['problems']
print(json.dumps(dict(board_sha256=pcb,inspection_archive_sha256=sha(F/'inspection-only-cam.tar.gz'),verified_CAM_files=len(files),verified_views_or_overlays=len(imgs),exact_semantic_erc_warnings=sum(norm(erc).values()),coupon_solver_cases=len(rows),service_controlled_minmax_ohm=[min(service),max(service)],uncontrolled_minmax_ohm=[min(generic),max(generic)],channels_checked=len(paths),remaining_holds=['return/launch discontinuities and retained out-of-window impedance corners','J530/J610 fork skew, real data link validation','grouped contact current, all-loaded VCONN and thermal/pack window','fabricator/assembler, licensing, sourcing and mounted system qualification']),indent=2))
