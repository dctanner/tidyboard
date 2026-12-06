"""Re-open artifacts, compare ERC identities, X2/drill partitions and hash-bound MNA, port, timing, BOM & image receipts. No release switch capable of turning this into approval."""
import csv,json,hashlib,gzip,tarfile,tempfile,subprocess,sys,re,os
from pathlib import Path
D=Path(__file__).resolve().parent;R=D.parents[1];H=R/'hardware/mobileclose-verify';E=D/'evidence';B=H/'tidyboard.kicad_pcb';sha=lambda b:hashlib.sha256(b).hexdigest();load=lambda p:json.load(gzip.open(p) if str(p).endswith('.gz') else open(p));s=sha(B.read_bytes());rc=load(E/'receipt.json');assert s==rc['native'] and not rc['release']
for r,h in rc['files'].items():assert sha((R/r).read_bytes())==h,r
for r,h in rc['fw'].items():assert sha((D/'fw'/r).read_bytes())==h,r
for n in ('saved','refill'):
 j=load(E/(n+'.json'));assert j['kicad_version'].startswith('10.') and not any(j[k]for k in ('violations','unconnected_items','schematic_parity'))
def canonical(j):return sorted((s['path'],x['type'],x['severity'],x['description'],tuple(sorted((i['description'],str(i['pos'])) for i in x['items']))) for s in j['sheets']for x in s['violations'])
assert canonical(load(E/'erc.json.gz'))==canonical(load(D.parent/'pragmatic-fit/evidence/erc.json.gz'));reg=load(E/'register.json.gz');assert reg['board_sha256']==s and len(reg['stack']['layers'])==6 and abs(reg['outline']['exact_CAM_arc_integral_mm2']-10103.735)<.001
with tarfile.open(E/'INSPECTION-ONLY-CAM.tgz') as f:films={Path(m.name).name:sha(f.extractfile(m).read())for m in f.getmembers()if m.isfile()};assert all(films[k]==v for k,v in reg['films_sha256'].items()) and sha((E/'INSPECTION-ONLY-CAM.tgz').read_bytes())==rc['CAM_archive']
key='adjacent_plane_projection_mm_total_GND_5V';pr=load(D.parent/'pragmatic-fit/evidence/register.json.gz')[key];assert pr.keys()==reg[key].keys()and all(max(abs(x-y)for x,y in zip(vals,reg[key][n]))<.0001 for n,vals in pr.items());assert '1294 numbered pin identities, 372 distinct nets. Zero geometric open or short' in (E/'film.log').read_text();part=load(E/'partitions.json.gz');pins={c['labels'][0]:set(map(tuple,c['pins']))for c in part['components']if c['labels']};assert pins['CORE5_SRC']=={('U500','4'),('R970','1')} and pins['HOST5_SRC']=={('U635',str(n))for n in (5,8,9)}|{('R971','1')}
for n,u,p,r in [('SAF_SDA',27,'4','R949'),('SAF_SCL',28,'5','R950')]:assert pins[n]=={('U940',str(u)),('U970',p),('U971',p),(r,'1')}
for i,net in [(970,'+5V'),(971,'HOST5_REG')]:
 u,r='U'+str(i),'R'+str(i);assert {(r,'4'),(u,'8')}<=pins[net] and pins['KPLUS'+str(i)]=={(r,'2'),(u,'10')} and pins['KMINUS'+str(i)]=={(r,'3'),(u,'9')}
for n in ('pins','film'):print((E/(n+'.log')).read_text().splitlines()[0]);
budget=load(E/'model.json');assert budget['board']==s and budget['qualification'] is False
scratch=R/'.git'/'verify-audit';scratch.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=scratch)as tmp:
 t=Path(tmp)
 for n in ('ports.075.json','ports.15.json','ports.075.json.idle','ports.15.json.idle','dynamic.json'):(t/n).write_bytes(gzip.decompress((E/(n+'.gz')).read_bytes()))
 (t/'path.15.json').write_bytes((E/'path.15.json').read_bytes());assert json.loads(subprocess.check_output([sys.executable,'-B',str(D/'model.py'),str(t)]))==budget
 assert json.loads(subprocess.check_output([sys.executable,'-B',str(D/'plant.py')]))==load(E/'plant.json');dy=load(t/'dynamic.json');assert dy['board_sha256']==s and all(sha((E/('ports.075.json.z'+o)).read_bytes())==v for o,v in dy['matrix_sha256'].items());assert all(load(E/('path.'+a+'.json'))['board_sha256']==s for a in ('15','30'))
pop=list(csv.DictReader(open(H/'population.csv')));assert len([x for x in pop if x['population']=='fit'])==312;delta={r['reference']:r for r in csv.DictReader(open(H/'delta-bom.csv'))};mp={r['MPN']for r in csv.DictReader(open(D/'actual-mpn.csv'))};base={r['ref']:r for r in csv.DictReader(open(R/'hardware/pragmatic-fit/population.csv'))};assert all(delta[r['ref']]['MPN']==r['candidate_mpn']for r in pop if r['change']!='retained');assert all(r['candidate_mpn'] in mp for r in pop if r['population']=='fit'and(base.get(r['ref'],{}).get('candidate_mpn')!=r['candidate_mpn']));assert len(list(csv.DictReader(open(D/'service-harness.csv'))))>=24
for name in ('service-registration','artwork-registration','manifest'):
 q=load(D/'views'/(name+'.json'));assert q['board_sha256']==s
 if name=='service-registration':assert all(sha((D/'views'/p).read_bytes())==v for p,v in q['images'].items())
 if name=='artwork-registration':assert all(sha((D/'views'/v['file']).read_bytes())==v['sha256']for v in q['images'])
 if name=='manifest'and '--private-images' in sys.argv:
  where=Path(sys.argv[sys.argv.index('--private-images')+1]);assert all(sha((where/v['image']).read_bytes())==v['sha256'] for v in q['views'])
print('PASS offline combined article; 42 inherited ERC warnings and 4 unlabelled islands. No operational qualification.')
if '--release'in sys.argv:print('REFUSED: strict endpoint/service conflict, unverified current trajectories/clock, no pack/CM5/actuator/parking and single-fault qualification.');raise SystemExit(3)
