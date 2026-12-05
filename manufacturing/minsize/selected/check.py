"""Fast OFFLINE checkout consistency check; does not replace recalculating KiCad/CAM/fit/current."""
import collections,csv,gzip,hashlib,json,tarfile
from pathlib import Path
D=Path(__file__).resolve().parent;ROOT=D.parents[2];H=ROOT/'hardware/tidyboard';C=H/'checks/selected';R=ROOT/'review/selected'
def j(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sums(path):return {name:h for h,name in (s.split('  ',1) for s in path.read_text().splitlines())}
def run():
 manifest=sums(D/'proof.sha256');assert len(manifest)==49 and all(sha(ROOT/n)==s for n,s in manifest.items()),'committed evidence hash mismatch'
 h=sha(H/'tidyboard.kicad_pcb');assert h=='a53401dc7193c1fb103e620e53b6b2040219e52ac3be5b12faed414d2c9b2e76'
 a=j(D/'evidence/selected-angled.json');g=j(C/'geometry.json');p=j(D/'evidence/selected-panel.json')[0];ins=j(C/'inspection.json');fit=j(C/'fit.json');assert {a['output_sha256'],g['revised']['native_sha256'],p['sha256'],ins['board_sha256'],j(C/'assembly/summary.json')['board_sha256'],j(C/'loads.json')['board_sha256'],j(C/'pack-loops.json')['native_sha256']}=={h}
 assert g['revised']['dimensions_mm']==[120.,137.375] and abs(p['actual_area_mm2']-12761.3937)<.001 and [x['achieved'] for x in p['panels'][1::2]]==[2,8,12]
 assert g['unchanged_critical_native_tracks_arcs_vias']==885 and max(g['near_field_GND_removed_mm2'].values())<1e-6;assert all(x['symmetric_difference_mm2']==0 for x in g['actual_X2'].values())
 for mode in ('saved','refill'):
  d=j(C/f'drc-{mode}.json');assert not (d['violations']+d['unconnected_items']+d['schematic_parity'])
 assert not fit['objections'] and fit['underside']['stack_nominal_mm']==4.0 and all(not fit['vertical_harness_review'][r]['adjacent_bodies_for_z_review'] for r in ('J202','J203'))
 assert collections.Counter(v['severity'] for s in json.loads(gzip.decompress((C/'erc.json.gz').read_bytes()))['sheets'] for v in s['violations'])=={'warning':41}
 assert (ins['registered_holes'],ins['distinct_fill_cap_holes'],ins['paste_openings'])==(676,284,999) and '322 distinct named nets. Geometric opens: {}; geometric shorts: {}' in (C/'cam.txt').read_text()
 with tarfile.open(C/'inspection-only-cam.tar.gz') as t:actual={m.name.removeprefix('./'):hashlib.sha256(t.extractfile(m).read()).hexdigest() for m in t if m.isfile()};assert len(actual)==16 and actual==sums(C/'cam.sha256')
 imgs=sums(R/'images.sha256');assert len(imgs)==6 and all(sha(R/n)==s for n,s in imgs.items());assert (R/'native.sha256').read_text().split()[0]==h
 for f in ('bom-per-ref.csv','grouped-materials.csv'):assert (C/'assembly'/f).read_bytes()==(ROOT/'manufacturing/final/data'/f).read_bytes()
 print(h,': selected board, evidence, CAM contents and 6 images consistent; HOLD release')
if __name__=='__main__':run()
