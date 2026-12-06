"""Independent same-revision physical/native/XML/film, unchanged rules/ERC and 247 fitted witnesses. Refuses build/release."""
from pathlib import Path
import collections,csv,gzip,json,hashlib,sys,subprocess,xml.etree.ElementTree as ET
import pcbnew as k
p=Path(sys.argv[1]);r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'manufacturing/assembly'));from audit import erc
sys.path.insert(0,str(r/'manufacturing/size25'));from population import partitions
s=p/'trial/hardware/size25-six';h=r/'hardware/size25-six';bfile=s/'tidyboard.kicad_pcb';load=lambda n:json.loads((p/n).read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest(); exp={(q['assembled_ref'],q['pad']):q['assembled_pcb_net'] for q in csv.DictReader(subprocess.check_output([sys.executable,str(Path(__file__).with_name('pins.py'))],text=True).splitlines())};xml=ET.parse(p/'pins.xml'); xm={(q.get('ref'),q.get('pin')):n.get('name').replace('/','{slash}') if n.get('name').startswith('unconnected-') else n.get('name') for n in xml.findall('.//nets/net') for q in n.findall('node')};assert xm==exp and len(xm)==1054; b=k.LoadBoard(str(bfile));b.BuildConnectivity();cx=b.GetConnectivity();nn={};groups=collections.defaultdict(set);reps={}
for pad in b.GetPads():
 if pad.GetNumber():
  key=pad.GetParentFootprint().GetReference(),pad.GetNumber();n=pad.GetNetname();assert exp[key]==n;nn[key]=n;groups[n].add(pad.m_Uuid.AsString());reps[n]=pad
assert nn==exp and len(groups)==321
for n,v in reps.items():assert groups[n]=={q.m_Uuid.AsString() for q in cx.GetConnectedItems(v) if q.GetClass()=='PAD' and q.GetNumber()}
ref=json.loads((r/'review/harness-fuse/proof/saved.json').read_text());
for n in ['saved','refill']:
 q=load(n+'.json');assert q['ignored_checks']==ref['ignored_checks'] and not any(q[k] for k in ['violations','unconnected_items','schematic_parity'])
for f in ['tidyboard.kicad_pro','tidyboard.kicad_dru']:assert (h/f).read_bytes()==(s/f).read_bytes();
e=erc(load('erc.json'));assert e==erc(json.load(gzip.open(r/'review/harness-fuse/proof/erc.json.gz'))) and sum(e.values())==41;reg=load('register.json');par=load('partitions.json');assert reg['board_sha256']==sha(bfile);assert par['components']==partitions(exp) and par['film_sha256']==reg['films_sha256']=={f.name:sha(f) for f in (p/'films').iterdir()};features=load('features.json');process=load('process.json');assert not features['issues'] and not process['mismatches'] and process['board_sha256']==sha(bfile) and process['registered_drills']==sum(reg['drills'].values()) and all(x['below_0p66']==0 for x in process['stencil'].values());assembly=load('assembly.json'); assert assembly['native_count']==247 and assembly['native_step_sha256']==sha(p/'native-all.step');print(json.dumps({'board':sha(bfile),'active_frozen':sha(h/'tidyboard.kicad_pcb'),'saved_refill_clear':True,'rules_exclusions_unchanged':True,'ERC_inherited_warning_identities':41,'physical_native_XML_X2_pin_IDs':len(exp),'named_islands':len(groups),'drill':reg['drills'],'process_exceptions':0,'fitted_step':assembly['native_step_sha256'],'fitted_occurrences':247,'inspection_only':True,'release':False},indent=2));
if '--release' in sys.argv:raise SystemExit('REFUSED: below-minimum charge switching, hot/mixed-load/fault qualification absent')
