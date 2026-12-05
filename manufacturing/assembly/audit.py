#!/usr/bin/env python3
"""Offline cross-check of active inputs, independent film partition, evidence and release holds."""
import argparse, collections, csv, gzip, hashlib, json, sys, tarfile
from pathlib import Path
M=Path(__file__).resolve().parent; ROOT=M.parents[1]; H=ROOT/'hardware/tidyboard';E=H/'checks/consolidated';R=ROOT/'review/render-assets';PCB=H/'tidyboard.kicad_pcb';BOM=E/'bom/bom-per-ref.csv'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
def check(c,msg):
 if not c:raise ValueError(msg)
def erc(d):
 def item(i):return i['description'],i['pos']['x'],i['pos']['y'],None if i['description'].startswith('Symbol #FLG01 Pin 1 ') else i['uuid']
 return collections.Counter((s['path'],v['type'],v['severity'],v['description'],tuple(sorted(item(i) for i in v['items']))) for s in d['sheets'] for v in s['violations'])
def audit(images=None):
 for row in (M/'proof.sha256').read_text().splitlines():
  digest,p=row.split('  ',1);check(sha(ROOT/p)==digest,p+': proof/input digest differs')
 board=sha(PCB);check(board==(E/'native.sha256').read_text().strip()==read(E/'bom/summary.json')['board_sha256']==read(M/'physical-edits.json')['result_sha256'],'active native')
 for name in ['saved','refill']:
  d=read(E/(name+'.json'));check(not any(d[x] for x in ['violations','unconnected_items','schematic_parity']) and d['kicad_version']=='10.0.8','native '+name)
 old=erc(read(H/'checks/selected/erc.json.gz'));now=erc(read(E/'erc.json.gz'));check(now==old and sum(now.values())==41 and all(k[2]=='warning' for k in now),'ERC changed')
 with tarfile.open(E/'inspection-films.tar.gz') as t:films={Path(a.name).name:hashlib.sha256(t.extractfile(a).read()).hexdigest() for a in t if a.isfile()}
 d=read(E/'partitions.json.gz');check(len(films)==16 and films==dict((s.split('  ',1)[1],s.split('  ',1)[0]) for s in (E/'films.sha256').read_text().splitlines())==d['film_sha256'],'inspection film signatures');wanted={(r['assembled_ref'],r['pad']):r['assembled_pcb_net'] for r in csv.DictReader((H/'checks/all-pins.csv').open())};actual={}
 for c in d['components']:
  check(len(c['labels'])==1,'mixed copper component');n=c['labels'][0]
  for p in c['pins']:
   key=tuple(p);check(key not in actual,'multiple copper islands at pin');actual[key]=n
 check(actual==wanted and len(actual)==1056 and len(d['components'])==len(set(actual.values()))==322,'physical pin partitions')
 body=read(E/'interference.json');check(body['board_sha256']==board and body['overlay_sha256']==read(R/'consolidated/native-proof.json')['assembled_sha256'] and body['occurrences']==248 and body['total_pairs']==30628 and not body['boolean_failures'] and {tuple(v['refs']) for v in body['positive_common_volumes']}=={('CN1','MODULE1'),('CN2','MODULE1')},'fitted interference screen')
 f=read(E/'features.json.gz');shop=read(E/'shop.json');check(not f['issues'] and f['registered_drills']==shop['registered_holes']==677 and shop['plated']==665 and shop['paste_openings']==999,'process');check(not read(E/'fit.json')['objections'] and read(E/'installed.json')['native_sha256']==board,'fit');ledger=read(M/'physical-edits.json');check(ledger['critical_native_primitives_unchanged']==990,'critical register');check(len(read(E/'paths.json'))==19,'missing routed SI spans');check(read(E/'reference.json')==read(M/'exchange-reference.json'),'changed reference plane/transition screen')
 for row in read(M/'panel-five.json'):
  c,=[v for v in read(M/'cost.json')['rows'].values() if v['hash']==row['sha256']];check(abs(c['laminate_mm2']-row['actual_area_mm2'])<.001 and abs(c['perimeter_mm']-row['nominal_route_per_board_mm'])<.001,'panel geometry')
  for p in row['panels']:
   if p['method']=='best-grid-or-180deg-pair':
    s='x'.join(str(int(x)) for x in p['panel_mm']);check(c['panel'][s]['units']==p['achieved'] and c['panel'][s]['panels']==p['panels_for_qty'],'panel count')
 load=read(E/'hot/loads.json');check(load['board_sha256']==board and load['simultaneous_A']=={'VBUS':[1.5,1.5],'VCONN':[.25,.20],'5V_total':8.5},'load fixture');check(bool(load['release_holds']),'release holds');
 for case in ('stress','distributed'):
  v=load['cases'][case]['minimum_V_at_4p96'];check(min(v['J530_V'],v['J611_V'])>=4.75 and max(v['VCONN0_V'],v['VCONN1_V'])<4.75,'VBUS/VCONN');
  for pitch in ('.075','.30'):check(read(E/'hot'/(case+pitch+'.json'))['board_sha256']==board,'mesh SHA')
 sys.path.insert(0,str(R));from test_manifest import test
 test(R/'consolidated',images,PCB,BOM,'CONSOLIDATED / 4eaa86f5 / INSPECTION ONLY');print('PASS: active project & evidence hashes, saved/refill/parity, historical 41 ERC warnings, 16 films, 1056 pins / 322 isolated nets, process, fit, SI, panel and hot-load holds')
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--images',type=Path);audit(ap.parse_args().images)
