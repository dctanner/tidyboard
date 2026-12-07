"""Replace only five exact per-ref engineering selections; no substitute for quotes/lot traceability."""
import csv,sys,json
from pathlib import Path
base=Path('review/compact-bias/evidence/bom-per-ref.csv');dst=Path(sys.argv[1]);refs=set(json.loads(Path('review/lowz-fets/poses.json').read_text()));rows=list(csv.DictReader(base.open()));
for r in rows:
 if r['ref'] not in refs:continue
 assert r['candidate_mpn']=='CSD18535KCS' and r['place_method']=='secondary PTH';r.update(value='CSD18540Q5B',footprint='TidyJoined:TI_Q5B_GDS',candidate_mpn='CSD18540Q5B',lcsc='C86513',catalog_package='VSON-8(5x6)',catalog_stock_snapshot='15',place_method='SMT',basis='SLPS488B pages 8-9: Q5B lands/stencil; schematic GDS aliases',condition='Physical 4=G/logical 1, 5-8 and EP=D/2, 1-3=S/3. Planar Type VII capped land vias. Production hold: SOA, VGS, HF1 coordination, thermal, X-ray and reel orientation.',sourcing='Engineering only; LCSC snapshot 2026-12-04. No order.')
with dst.open('w') as f:w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
