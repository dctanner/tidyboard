"""Cross-bind engineering receipts on this monitor-only native. --release always refuses."""
import hashlib,json,gzip,csv,io,tarfile,sys
from pathlib import Path
from collections import Counter
from metrology import cases
from timing import result as timing_cases
D=Path(__file__).resolve().parent;R=D.parents[1];E=D/'evidence';H=R/'hardware/mobileclose-monitor';sha=lambda blob:hashlib.sha256(blob).hexdigest();B=sha((H/'tidyboard.kicad_pcb').read_bytes());load=lambda p:json.load(gzip.open(p) if str(p).endswith('.gz') else open(p));assert load(E/'timing.json')==timing_cases();d=load(E/'transfer.json');assert d['board_sha256']==B and d['results']==json.loads(json.dumps(cases()));g=load(E/'geom.json');assert g['native']==B and g['population']==sha((H/'population.csv').read_bytes()) and g['fitted']==[281,287];r=load(E/'register.json.gz');assert r['board_sha256']==B and len(r['stack']['layers'])==6 and abs(r['outline']['exact_CAM_arc_integral_mm2']-9729.335)<.001
with tarfile.open(E/'INSPECTION-ONLY.tgz') as f:
 files={Path(m.name).name:sha(f.extractfile(m).read()) for m in f.getmembers() if m.isfile()};assert all(files[k]==v for k,v in r['films_sha256'].items())
for n in ('saved','refill'):
 j=load(E/(n+'.json'));assert not any(j[k] for k in ('schematic_parity','violations','unconnected_items'))
canonical=lambda j:sorted((s['path'],x['type'],x['severity'],x['description'],tuple(sorted((i['description'],str(i['pos'])) for i in x['items']))) for s in j['sheets'] for x in s['violations']);assert canonical(load(E/'erc.json.gz'))==canonical(load(D.parent/'pragmatic-fit/evidence/erc.json.gz'));f=(E/'film.log').read_text();assert '1200 numbered pin identities, 355 distinct nets. Zero geometric open or short on named nets.' in f;part=load(E/'partitions.json.gz');components={c['labels'][0]:{tuple(pin) for pin in c['pins']} for c in part['components'] if c['labels']};assert components['CORE5_SRC']=={('U500','4'),('R970','1')} and components['HOST5_SRC']=={('U635','5'),('U635','8'),('U635','9'),('R971','1')};
for i,u,r0,loadnet in [(970,'U970','R970','+5V'),(971,'U971','R971','HOST5_REG')]:
 assert {(u,'8'),(r0,'4')}<=components[loadnet] and components['KPLUS'+str(i)]=={(r0,'2'),(u,'10')} and components['KMINUS'+str(i)]=={(r0,'3'),(u,'9')}
for mesh in ('.075','.15'):
 j=load(E/('ports'+mesh+'.json.gz'));assert j['board_sha256']==B;rows=j['rows'];assert len(rows)==64 and max(x['KCL_A'] for x in rows)<20e-6;r7=[x for x in rows if x['mode']=='usb7'];assert len(r7)==16 and {x['phase'] for x in r7}=={'motor-shed','no-assist','steady','brief'};assert all(abs(x['host_A']+x['other5_A']-7)<1e-9 and min(x[k] for k in ('J530_V','J611_V','VCONN0_V','VCONN1_V','CM5_V'))>=4.75 for x in r7);print(mesh,'7 A min across 4 orientations/4 phases:',[round(min(x[k] for x in r7),5) for k in ('J530_V','J611_V','VCONN0_V','VCONN1_V','CM5_V')]);hi=load(E/('ports'+mesh+'.json.idle.gz'));assert hi['board_sha256']==B and len(hi['rows'])==384 and max(max(x[k] for k in ('J530_V','J611_V')) for x in hi['rows'])<=5.5
j=load(E/'dynamic.json.gz');assert j['board_sha256']==B and len(j['rows'])==1024 and all(sha((E/('ports.075.json.z'+k)).read_bytes())==v for k,v in j['matrix_sha256'].items());
for x in j['rows']:
 assert max(x['max_V'][k] for k in ('J530','J611','VC0','VC1'))<=5.50
 p=x['profile'];valid={'both-loaded':['J530','J611','VC0','VC1'],'both-attach-limit':[],'J530-retained':['J530','VC0'],'J611-retained':['J611','VC1']}[p];assert all(x['min_V'][k]>=4.75 for k in valid);assert x['min_V']['BUCK']>=4.75
print('Fresh physical cut/thermal-DC/transient/receipt/measurement tests pass OFFLINE. Mechanism is sensing, not a hard allocation. Fitted monitor-only article has no actuator or safe master.')
if '--release' in sys.argv:raise SystemExit('REFUSED: no independent full-window board grant, demonstrated metrology drift/open-wire control, coordinated fault/ticket nor qualified thermal/mechanical/pack/harness evidence.')
