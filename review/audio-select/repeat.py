"""Independent two-compile comparison. Ignore date fields only by authenticating each run's own films first. Collect no raw CAM in Git."""
from pathlib import Path
import sys,json,hashlib,collections
P,Q=map(Path,sys.argv[1:]);assert P.resolve()!=Q.resolve();J=lambda p:json.loads(p.read_bytes());H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();h=H(Path('hardware/audio-select/tidyboard.kicad_pcb'));assert h=='90394a26a1a07f6f98aa0972130e6511ef3bd14f0c0ec08f26de5a642e4209ac';records=[]
for w in (P,Q):
 reg=J(w/'register.json');part=J(w/'partitions.json');hashes={p.name:H(p) for p in (w/'films').iterdir()};assert len(hashes)==16 and reg.pop('films_sha256')==part.pop('film_sha256')==hashes and H(w/'src/hardware/audio-select/tidyboard.kicad_pcb')==reg['board_sha256']==h;assert all(not J(w/(mode+'.json'))[n] for n in ('violations','schematic_parity','unconnected_items') for mode in ('saved','refill'));erc=sorted((v['severity'],v['type'],v['description'],sorted(i['description'] for i in v['items'])) for s in J(w/'erc.json')['sheets'] for v in s['violations']);assert collections.Counter(r[0] for r in erc)=={'warning':41};can=[]
 for f in ('cans/can-films.json','cans/fr-films.json'):
  j=J(w/f);per=j.pop('films');assert per and all(hashes[k]==v for k,v in per.items());can.append(j)
 records.append((reg,part,erc,can))
assert records[0]==records[1];identical={n:H(P/n) for n in ('expected.csv','film.log','logic.json','idle.json','mic-film.json')};assert all(H(Q/n)==v for n,v in identical.items());print(json.dumps(dict(native=h,independent_compiles=2,invariant_geometry=True,pinned_pin_identities=sum(len(c['pins']) for c in records[0][1]['components']),named_components=len(records[0][1]['components']),identical_receipts=identical),indent=2))
