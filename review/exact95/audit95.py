"""Offline engineering evidence gate, not release authorization. Run from any directory.
--fresh DIR validates a second native/CAM run without depending on timestamps.
--images DIR additionally verifies bytes of all private PNGs. --release must refuse.
"""
from pathlib import Path
import argparse,csv,hashlib,json,tarfile,sys
D=Path(__file__).resolve().parent;R=D.parents[1];H=R/'hardware/exact95';N=D/'native';M=D/'models';P=D/'power';B=H/'tidyboard.kicad_pcb';BOM=D/'bom/bom-per-ref.csv'; F=R/'hardware/tidyboard/checks/consolidated'
sys.path.insert(0,str(R/'manufacturing/assembly'));from audit import sha,check,read,erc
sys.path.insert(0,str(R/'review/render-assets'));from test_manifest import test

def audit(images,fresh):
    for line in (D/'evidence.sha256').read_text().splitlines():
        h,p=line.split('  ',1); check(sha(R/p)==h,'changed input/report: '+p)
    board=sha(B); check(board==(N/'native.sha256').read_text().split()[0]==read(D/'bom/summary.json')['board_sha256'],'board/BOM');check(BOM.read_bytes()==(F/'bom/bom-per-ref.csv').read_bytes(),'BOM differs from fallback')
    for name in ['saved','refill']:
        v=read((fresh or N)/(name+'.json'));check(v['kicad_version']=='10.0.8' and not any(v[k] for k in ['violations','unconnected_items','schematic_parity']),'DRC: '+name)
    e=erc(read(fresh/'erc.json' if fresh else N/'erc.json.gz'));check(e==erc(read(F/'erc.json.gz')) and sum(e.values())==41 and all(k[2]=='warning' for k in e),'ERC differs')
    parts=read(fresh/'partitions.json' if fresh else N/'partitions.json.gz');cam=fresh/'inspection-only.tgz' if fresh else N/'inspection-only.tgz'
    with tarfile.open(cam) as t: hashes={Path(f.name).name:hashlib.sha256(t.extractfile(f).read()).hexdigest() for f in t if f.isfile()}
    check(len(hashes)==16 and hashes==parts['film_sha256'],'inspection films not bound to partition proof');wanted={(r['assembled_ref'],r['pad']):r['assembled_pcb_net'] for r in csv.DictReader((R/'hardware/tidyboard/checks/all-pins.csv').open())};actual={}
    for c in parts['components']:
        check(len(c['labels'])==1,'mixed nets');
        for key in map(tuple,c['pins']):check(key not in actual,'split pin: '+str(key));actual[key]=c['labels'][0]
    check(actual==wanted and len(actual)==1056 and len(parts['components'])==len(set(actual.values()))==322,'wrong geometric partitions');check(parts['components']==read(N/'partitions.json.gz')['components'],'divergent pin partitions')
    if fresh:
        from film_equivalence import film_digests
        check(film_digests(fresh/'films')==read(N/'film-equivalence.json')['timestamp_normalized_same_digests'],'fresh CAM geometry or process attributes differ');check(board==(fresh/'native.sha256').read_text().split()[0],'fresh native SHA')
    proc=read((fresh or N)/'process.json');check(proc==read(N/'process.json') and proc['board_sha256']==board and not proc['mismatches'] and proc['unique_in_land_by_kind']=={'via':235,'PTH':6},'cap/drill registration');f=read(fresh/'features.json' if fresh else N/'features.json.gz');check(not f['issues'] and f['registered_drills']==791,'process findings');
    for name in ['paths','panel','fit']:
        check(read((fresh or N)/(name+'.json'))==read(N/(name+'.json')),name+' differs')
    panel,=read(N/'panel.json');check(panel['sha256']==board and panel['actual_box_mm']==[95,100] and [p['achieved'] for p in panel['panels'][1::2]]==[4,12,24],'panel');check(not read(N/'fit.json')['objections'],'nominal fit objection');
    geom=read(N/'geometry.json')['exact']; check(geom['board_sha256']==board and (geom['footprints'],geom['layers'],geom['native_edges'],geom['round_arcs'])==(275,6,8,4),'native register')
    for m in ('.30','.075'):
        h=read(P/f'host-{m}.json');rows=[r for r in h['rows'] if r['load_case']=='distributed 8.50 A' and r['Cu_C']==80];check(h['board_sha256']==board and len(h['rows'])==16 and len(rows)==4 and min(min(r['J530_V'],r['J611_V']) for r in rows)>=4.75 and max(max(r['VCONN0_V'],r['VCONN1_V']) for r in rows)<4.75,'host or VCONN status changed')
    for m in ('.15','.075'):
        c=read(P/f'coupled-{m}.json');check(c['board_sha256']==board and len(c['rows'])==12 and all('refusal' not in r and r['J611_V']>=4.75 and r['J530_V']>=4.75 for r in c['rows']),'coupled model');
    for m in ('.15','.30'):
        p=read(P/f'pack-{m}.json');check(p['board_sha256']==board and set(p['case'])=={'run_steady','run_1s','charge_only'} and all('refusal' not in r and r['max_residual_A']<.00002 for rows in p['case'].values() for r in rows),'pack model')
    test(M,images,B,BOM,'Exact 95 final');extra=read(M/'details.json');check(extra['board_sha256']==board and extra['overlay_sha256']==read(M/'coverage.json')['assembled_sha256'] and extra['bom_sha256']==sha(BOM) and {r['image'] for r in extra['views']}=={'detail-HDMI1.png','detail-J530.png'},'extra view register')
    if images:
        for r in extra['views']:check(sha(images/r['image'])==r['sha256'],'extra PNG changed: '+r['image'])
    body=read(M/'interference.json');check(body['board_sha256']==board and body['overlay_sha256']==read(M/'native-proof.json')['assembled_sha256'] and not body['boolean_failures'] and {tuple(x['refs']) for x in body['positive_common_volumes']}=={('CN1','MODULE1'),('CN2','MODULE1')},'solid intersections');check(read(M/'installed.json')['native_sha256']==board,'installed model');print('ENGINEERING PASS: 1,056 identities / 322 named islands; DRC, ERC warning identity, process, panel, fit, power and private model registers. NOT RELEASED.')
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--images',type=Path);ap.add_argument('--fresh',type=Path);ap.add_argument('--release',action='store_true');a=ap.parse_args();audit(a.images,a.fresh)
    if a.release:sys.exit('RELEASE REFUSED: loaded VCONN below target; tiny VBUS margin; mechanical support, mated contacts, process, thermal/protection, SI and bench gates remain open.')
