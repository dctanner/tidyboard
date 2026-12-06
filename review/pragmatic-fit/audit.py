"""Local negative gate, no hardware operation and no path to positive release. Checks receipts, not a substitute for fresh CAM export/solve."""
from pathlib import Path
import hashlib,gzip,json,tarfile,csv,sys
from railcheck import check
D=Path(__file__).resolve().parent;E=D/'evidence';H=D.parents[1]/'hardware/pragmatic-fit';sha=lambda b:hashlib.sha256(b).hexdigest();B=sha((H/'tidyboard.kicad_pcb').read_bytes());assert B=='59e93e50b4b3f6386228f3f0c76110b3e8f81b6336f648a21251212b366b8c16'
def read(n):
 p=E/n;return json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
reg=read('register.json.gz');orig=read('selected-register.json.gz');assert reg['board_sha256']==B and orig['board_sha256']==sha((H.parent/'size25-six/tidyboard.kicad_pcb').read_bytes());assert reg['stack']==orig['stack'] and len(reg['stack']['layers'])==6
with tarfile.open(E/'INSPECTION-NOT-FOR-FAB.tgz')as tar:
 hashes={Path(m.name).name:sha(tar.extractfile(m).read())for m in tar if m.isfile()};assert hashes==reg['films_sha256']
for n in ('saved','refill'):assert all(read(n+'.json')[k]==[]for k in ('violations','unconnected_items','schematic_parity'))
assert B in (E/'pins.log').read_text() and '1168 numbered pin identities, 345 distinct nets. Zero geometric open or short' in (E/'film.log').read_text() and check()==33
assert [v['severity'] for s in read('erc.json.gz')['sheets']for v in s['violations']]==['warning']*42
q='adjacent_plane_projection_mm_total_GND_5V';assert reg[q].keys()==orig[q].keys() and max(abs(row[i]-orig[q][n][i]) for n,row in reg[q].items() for i in (0,1))<.0001
s=read('assembly.json');assert s['board_sha256']==B and s['population_sha256']==sha((H/'population.csv').read_bytes()) and s['fitted']==[246,281] and s['fit']['objections']==[] and s['fit']['underside']['cm5_bounds_loaded'];views=json.loads((D/'views/manifest.json').read_text());assert views['board_sha256']==B and len(views['views'])==4 and len({v['sha256'] for v in views['views']})==4
if '--images' in sys.argv:
 images=Path(sys.argv[sys.argv.index('--images')+1]);assert all(sha((images/v['image']).read_bytes())==v['sha256'] for v in views['views'])
assert views['models']['MODULE1']['asset']=='CM5R5-display-soldermask.step'
for p in ('path.15','path.30'):
 c=read(p+'.json');assert c['board_sha256']==B and len(c['case'])==14 and max(v['kcl_A']for v in c['case'].values())<2e-5
for a in ('.075','.15'):
 t=read('ports'+a+'.json.gz');rows=t['rows'];assert t['board_sha256']==B and len(rows)==48 and max(r['KCL_A']for r in rows)<2e-5 and all(r[k]>4.75 for r in rows for k in ('J530_V','J611_V','VCONN0_V','VCONN1_V','CM5_V'));idle=read('idle'+a+'.json.gz');assert idle['board_sha256']==B and len(idle['rows'])==384 and max(max(r[k] for k in ('J530_V','J611_V'))for r in idle['rows'])<5.50
u=read('dynamic.json.gz');assert u['board_sha256']==B and len(u['rows'])==1024;assert all(sha((E/('ports.075.json.z'+o)).read_bytes())==h for o,h in u['matrix_sha256'].items());assert all(min(r['min_V'][k] for k in ('J530','J611','VC0','VC1'))>=4.75 for r in u['rows']if r['profile']=='both-loaded') and max(r['max_V']['BUCK']for r in u['rows'])<5.5
bounds={'both-loaded':('J530','J611','VC0','VC1'),'both-attach-limit':(), 'J530-retained':('J530','VC0'),'J611-retained':('J611','VC1')}; assert {r['profile'] for r in u['rows']}==set(bounds)
for row in u['rows']:
 assert all(row['min_V'][k]>=4.75 for k in bounds[row['profile']]),('retained peer undervoltage',row['profile'])
 assert all(row['max_V'][k]<5.5 for k in ('J530','J611','VC0','VC1')),('mated overvoltage',row['profile'])
bu=read('budget.json');assert bu['native']==B and not bu['release'] and not bu['sliding_RMS_present'] and not bu['burst_ticket_present'] and bu['cable_trip_A'][1]<2 and bu['allocation']['host-current-limit-not-a-grant']['one_second_A']>8.;assert read('thermal.json')['native']==B
print(f'PASS combined inspection {B[:12]}: 1168 pins/345 nets/33 functional partitions; zero DRC/open/parity; two hot meshes, 1024 transient sensitivities, selected ground-projection recovered; 281 fitted. NO service release.')
if '--release' in sys.argv:sys.exit('REFUSED: installed thresholds deny service, no bounded split 5 V admission, ticket/RMS or qualified fault clearing/torque/harness.')
