"""Offline binding of three physical controls and local plots/solutions. NO operation permitted."""
from pathlib import Path
import json,gzip,hashlib,csv,io,collections,tarfile,sys
assert __debug__
D=Path(__file__).resolve().parent;R=D.parents[2];E=D/'evidence';P=D.parent/'evidence';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();L='949bfbd0daac271ebf5b0a8e347f4fa20f484daa0f4dca0584055bb7a9799403';N='fa7f273dc6940f2e8827688e382cad4e72c66bd0074ef9ad4ed607f28aafb8bf';B='fc8a07c546285d876cad1a3d0f1eba0ed5c3009cfdfbfa03d3549a4eac1c081a'
def read(p):return json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
for name,s in [('mobile7-local',L),('mobile7-candidate',N),('size25-six',B)]:assert sha(R/'hardware'/name/'tidyboard.kicad_pcb')==s
for n in ('saved','refill'):assert not any(read(E/(n+'.json'))[k] for k in ('violations','unconnected_items','schematic_parity'))
def warnings(p):return collections.Counter((s['path'],v['type'],v['severity'],v['description'],tuple(sorted((i['description'],i['pos']['x'],i['pos']['y']) for i in v['items']))) for s in read(p)['sheets'] for v in s['violations'])
er=warnings(E/'erc.json.gz');assert er==warnings(P/'baseline-erc.json.gz') and sum(er.values())==41
c=read(E/'convergence.json');assert c['source_sha256']==L and c['saved_equals_refill1'] and c['refill1_equals_refill2'];a=read(E/'register.json.gz');assert a['board_sha256']==L and abs(a['outline']['exact_CAM_arc_integral_mm2']-11218.725)<.001
p=read(E/'partitions.json.gz');assert not p['padless_or_mislabelled_routes'];nets={};seen={}
for row in p['components']:
 assert len(row['labels'])==1;n=row['labels'][0];assert n not in nets;nets[n]=True
 for pin in row['pins']:k=tuple(pin);assert k not in seen;seen[k]=n
pins={(r['assembled_ref'],r['pad']):r['assembled_pcb_net'] for r in csv.DictReader(io.StringIO(gzip.decompress((E/'pins.csv.gz').read_bytes()).decode()))};assert seen==pins and len(pins)==1392 and len(nets)==386
assert [pins['R936',str(i)] for i in range(1,5)]==['FIVE_IN','U941_KP','U941_KN','+5V'];assert pins['U941','2']=='U941_KP' and pins['U941','3']=='U941_KN' and pins['U500','4']==pins['R936','1']!=pins['R936','4']==pins['CN1','57']
with tarfile.open(E/'inspection-films.tgz') as t:assert {Path(m.name).name:hashlib.sha256(t.extractfile(m).read()).hexdigest() for m in t if m.isfile()}==p['film_sha256']
for m in ('.15','.075'):
 docs=[read(d/('ports'+m+'.json.gz')) for d in (E,P)]+[read(P/('uncut'+m+'.json.gz'))];assert [x['board_sha256'] for x in docs]==[L,N,B];idx=lambda d:[(v['mode'],v['phase'],v['orient']) for v in d['rows']];assert len(idx(docs[0]))==48 and idx(docs[0])==idx(docs[1])==idx(docs[2]);assert all(v['KCL_max_residual_A']<2e-5 for d in docs for v in d['rows']);cases=[min(v['J611_V'] for v in d['rows'] if v['mode']=='usb7') for d in docs];assert 4.73<cases[0]<4.75 and cases[1]<4.15 and cases[2]>4.75
for m in ('.15','.30'):
 h=read(E/('paths'+m+'.json'));assert h['board_sha256']==L and all(v['kcl_A']<2e-5 for v in h['case'].values());assert 3<h['case']['5v_input']['copper_mohm']<3.3
v=read(D/'views/manifest.json');assert v['board_sha256']==L and len(v['models'])==340 and len(v['views'])==4 and v['models']['R936'] and 'J301' not in v['models'];cost=read(D/'cost.json');assert cost['board_sha256']==L and cost['candidate']['placements']==339 and cost['additions']==93
if '--private-views' in sys.argv:
 for a in v['views']:assert sha(D/'views'/a['image'])==a['sha256']
usb7=[r for r in read(E/'ports.075.json.gz')['rows'] if r['mode']=='usb7'];assert len(usb7)==12
expected={'J530_V':4.74194,'J611_V':4.73680,'VCONN0_V':4.68483,'VCONN1_V':4.58606,'CM5_V':4.86730}
minimum={k:min(r[k] for r in usb7) for k in expected}
for k,v in expected.items():assert abs(minimum[k]-v)<.000006,(k,minimum[k],v)
assert max(minimum[k] for k in ('J530_V','J611_V','VCONN0_V','VCONN1_V'))<4.75
print('PASS inspection only, 949bfbd0. 1392 native/film land identities. Modeled USB7 minima: '+', '.join(f'{k}={v:.5f} V' for k,v in minimum.items())+'. Loaded VBUS and VCONN fail. No release.')
if '--release' in sys.argv:raise SystemExit('REFUSED: local bus, metrology and mechanical/pack protections unqualified.')
