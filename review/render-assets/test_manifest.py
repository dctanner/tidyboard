#!/usr/bin/env python3
"""Offline cross-check of published proof files (no KiCad or private STEP needed).
Optional --images checks the actual labeled local PNG bytes against the index.
"""
import argparse,csv,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def test(proof,images=None,board=None,bom=None,label='BASELINE ASSET PREVIEW'):
    def j(name):return json.loads((proof/name).read_bytes())
    def table(name):
        with (proof/name).open(newline='') as f:return list(csv.DictReader(f))
    lock=json.loads((HERE/'asset-lock.json').read_bytes());refs=set(lock['placements']);c=j('coverage.json');n=j('native-proof.json');s=j('surface-proof.json');v=j('images.json');
    require(len(refs)==c['count']==n['occurrences']==s['refs']==248 and not (c['unresolved'] or n['unresolved'] or s['missing']),'coverage');require(sha(HERE/'asset-lock.json')==c['lock_sha256']==s['lock_sha256'],'recipe digest');require(c['assembled_sha256']==n['assembled_sha256']==s['overlay_sha256']==v['overlay_sha256'],'assembly provenance');require(c['board_sha256']==n['board_sha256']==v['board_sha256'] and lock['bom_sha256']==c['bom_sha256']==n['bom_sha256']==v['bom_sha256'],'board/BOM provenance');
    for name,want in [('per-ref.csv',c['per_ref_sha256']),('native-occurrences.csv',n['per_ref_sha256']),('surface-check.csv',s['report_sha256'])]:
        rows=table(name);require(sha(proof/name)==want and len(rows)==len(refs) and {r['ref'] for r in rows}==refs,name+' missing/duplicate/stale rows')
    rows=table('surface-check.csv');require(all(not r['missing'] and r['hit']==r['pads'] and int(r['hit'])>0 for r in rows),'missing terminal');require(s['pad_witnesses']==sum(int(r['hit']) for r in rows),'sample count');pol=table('polarity.csv');require(len(pol)==35 and {r['role'] for r in pol if r['ref'] in ('LED1','U14') and r['pad']=='1'}=={'anode'},'polarity review');
    views={x['image'] for x in v['views']};require({'top-angle.png','bottom-angle.png','top-orthographic.png','bottom-orthographic.png','j401-detail.png','j800-detail.png','module-installed.png','module-lifted.png'}<=views and any('host-detail' in x for x in views) and any('power-detail' in x for x in views),'required views');require(bool(label) and label in v['label'],'wrong review label');
    if board:require(sha(board)==c['board_sha256'],'supplied native differs from proof')
    if bom:require(sha(bom)==c['bom_sha256'],'supplied BOM differs from proof')
    if images:
        for view in v['views']:require(sha(images/view['image'])==view['sha256'],'PNG digest: '+view['image'])
    print(f'PASS: {len(refs)} fitted references; {s["pad_witnesses"]} pad witnesses; {len(pol)} pin roles; {len(views)} labeled views; board {c["board_sha256"][:12]}')
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--proof',type=Path,default=HERE/'baseline');ap.add_argument('--images',type=Path);ap.add_argument('--board',type=Path);ap.add_argument('--bom',type=Path);ap.add_argument('--label',default='BASELINE ASSET PREVIEW');test(**vars(ap.parse_args()))
