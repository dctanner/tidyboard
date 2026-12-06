"""Compare native copper connected-component memberships, independently reconstructed eight films, and source pin map. Duplicate-number contacts remain physical occurrences."""
import pcbnew as k,json,os,csv,collections,hashlib
from pathlib import Path
O=Path(os.environ['TMPDIR']);B=Path(os.environ.get('CORE8_PROJECT',O/'project'))/'tidyboard.kicad_pcb';w=Path(os.environ.get('CORE8_EVIDENCE',O/'actual'));b=k.LoadBoard(str(B));b.BuildConnectivity();conn=b.GetConnectivity();pads={p.m_Uuid.AsString():p for p in b.GetPads() if p.GetNumber()};P={uuid:(q.GetParentFootprint().GetReference(),q.GetNumber()) for uuid,q in pads.items()};source={(r['assembled_ref'],r['pad']):r['assembled_pcb_net'] for r in csv.DictReader(open('hardware/tidyboard/checks/all-pins.csv'))};assert set(source)==set(P.values()) and len(source)==1056 and len(set(source.values()))==322
vis=set();groups=[]
for u,p in pads.items():
 assert source[P[u]]==p.GetNetname()
 if u in vis:continue
 g={x.m_Uuid.AsString() for x in conn.GetConnectedItems(p) if x.m_Uuid.AsString() in P};g.add(u);assert not g&vis;vis|=g;groups.append(tuple(sorted({P[i] for i in g})))
j=json.loads((w/'partitions.json').read_text());films=[tuple(sorted(tuple(p) for p in g['pins'])) for g in j['components']];C=collections.Counter(groups);G=collections.Counter(films);out={'native_sha256':hashlib.sha256(B.read_bytes()).hexdigest(),'native_physical_pin_instances':len(P),'unique_identities':len(set(P.values())),'labels':len(set(source.values())),'native_named_components':len(groups),'film_named_components':len(films),'native_only':[list(i) for i in (C-G).elements()],'film_only':[list(i) for i in (G-C).elements()]};(w/'source-components.json').write_text(json.dumps(out,indent=1)+'\n');print({k:v if not isinstance(v,list) else len(v) for k,v in out.items()})
