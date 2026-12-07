"""Fail closed for wrong board/BOM or a release request. No CAD invoked."""
import argparse,csv,json,hashlib,gzip
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--board',default='hardware/lowz-select/tidyboard.kicad_pcb');p.add_argument('--release',action='store_true');a=p.parse_args();D=Path(__file__).resolve().parent;R=D.parents[1];j=json.loads((D/'result.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for key,expected in j['raw_sha256'].items():
 if hashlib.sha256(gzip.decompress((D/'evidence'/(key.replace('/','-')+'.gz')).read_bytes())).hexdigest()!=expected:raise SystemExit('REFUSE: inconsistent raw evidence: '+key)
if a.release:raise SystemExit('REFUSE: unsupported hot/fault/physical qualification')
if sha(Path(a.board))!=j['board_sha256'] or any(sha(R/f)!=s for f,s in j['source_sha256'].items()):raise SystemExit('REFUSE: source/BOM/land/model mismatch')
assert j['board_sha256']=='9c2a43bf30cfe42a3568ee9ab0d5dbfbd71156204d900a57d8272f1bd9c55b24';assert len(j['repeat_passes'])==2 and all(s['named_nets']==325 and s['signed_pins']==1081 and s['flags']=={'via':311,'PTH':6}for s in j['repeat_passes']);assert j['STEP']['occurrences']==257 and not j['STEP']['clashes'] and j['STEP']['pairs']==32896;assert j['hot_contact_min_V']['.12']['0.211']>4.75>j['hot_contact_min_V']['.12']['0.25'];bom={r['ref']:r for r in csv.DictReader((R/'hardware/lowz-select/bom-per-ref.csv').open())};assert all(bom[r]['candidate_mpn']=='SISS76LDN-T1-GE3'and bom[r]['lcsc']=='C3289436' for r in ('Q101','Q102'));assert all(bom[r]['candidate_mpn']=='CSD18540Q5B' for r in ('Q201','Q202','Q301'));print('Matched exact charger-only routed CAD and archived evidence. Not a release.')
