"""Check exact committed native, hierarchy, plots/partitions, process, PVT, mesh and STEP scalar evidence. Does not issue a product release."""
import collections,csv,gzip,hashlib,json,sys
from pathlib import Path
D=Path(__file__).resolve().parent;R=D.parents[1];E=D/'evidence';B=R/'hardware/compact-hybrid/tidyboard.kicad_pcb';H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();J=lambda n:json.loads(gzip.decompress((E/n).read_bytes()) if n.endswith('.gz') else (E/n).read_bytes());g=J('gate.json');h=H(B);assert h==g['board_sha256'];
for line in (D/'inputs.sha256').read_text().splitlines():sha,path=line.split('  ',1);assert H(R/path)==sha,path
for name in ['register.json.gz','reference.json.gz','process.json','feedback.json','fitted.json.gz','assembly.json.gz','summary.json','views.json']:assert J(name)['board_sha256']==h,name
for name in ['saved.json','refill.json']:assert all(not J(name)[k] for k in ['violations','unconnected_items','schematic_parity'])
P=J('partitions.json.gz');assert P['film_sha256']==g['films'] and not P['padless_or_mislabelled_routes'] and len(P['components'])==333 and sum(len(q['pins'])for q in P['components'])==1113 and not J('features.json.gz')['issues'] and not J('process.json')['mismatches'] and len(J('as-plotted-before-capping.json')['mismatches'])==54
assert J('fitted.json.gz')['component_pairs']==34453 and J('summary.json')['population']=={'fit':262,'DNP':1,'copper only':22};assert len(J('views.json')['views'])==4 and len(J('paths.json.gz'))==19
for mesh in ('.15','.075'):
 d=J('corner'+mesh+'.json.gz');assert d['native_sha256']==h and d['operating']['0.25']['above_min_disconnect'] and J('feedback.json')['summary'][mesh]['25']['loaded']['0.211']['min']['cc611']>=4.75
a=J('feed.15.json.gz');assert a['board_sha256']==h and sum(z['sheet_loss_W']for z in a['case']['run_steady'])<1.94 and all('refusal' not in z for rows in a['case'].values() for z in rows)
if '--release' in sys.argv:raise SystemExit('REFUSED: inspection only; no manufacturing, order or energized use.')
print(h,'verified: actual reduced, integrated six-foil candidate; inspection only.')
