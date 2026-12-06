"""No production release. Final same-revision pin/N-C/DRC/ERC parity and mechanical selection checks."""
import collections,csv,json,sys,gzip,subprocess,hashlib,xml.etree.ElementTree as ET
from pathlib import Path
import pcbnew as k
from fabstack import require,sha,files
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'manufacturing/assembly'));from audit import erc
B,W=map(Path,sys.argv[1:3]); get=lambda f:json.loads((W/f).read_text()); base=lambda f:subprocess.check_output(['git','show','d82bc9a:hardware/exact95/'+f],cwd=ROOT)
require(B.name.endswith('.kicad_pcb') and sha(B)==(W/'board.sha256').read_text().split()[0],'source SHA drift')
a=json.loads(base('tidyboard.kicad_pro'));h=json.loads(B.with_suffix('.kicad_pro').read_text())
for key in ('erc','net_settings'):require(h[key]==a[key],key+' changed: audit separately')
require(a['board']['design_settings']==h['board']['design_settings'] and B.with_suffix('.kicad_dru').read_bytes()==base('tidyboard.kicad_dru'),'changed rules/exclusions require independent review, not an automated pass')
for r in ('saved','refill'):
    d=get(r+'.json');ref=json.loads((ROOT/'review/exact95/native/saved.json').read_text());require(d['ignored_checks']==ref['ignored_checks'] and d['included_severities']==ref['included_severities'] and not any(d[key] for key in ('violations','schematic_parity','unconnected_items')) and d['kicad_version']=='10.0.8','DRC/parity '+r)
e=erc(get('erc.json'));require(e==erc(json.load(gzip.open(ROOT/'review/exact95/native/erc.json.gz'))) and sum(e.values())==41,'ERC warning identity drift')
from population import pins,partitions,HARNESS
harness=sha(B)==HARNESS
exp={(r['assembled_ref'],r['pad']):r['assembled_pcb_net'] for r in pins(B)}
xml=ET.parse(W/'pins.xml');desired={(d.get('ref'),d.get('pin')):n.get('name').replace('/','{slash}') if n.get('name').startswith('unconnected-') else n.get('name') for n in xml.findall('.//nets/net') for d in n.findall('node')};require(desired==exp,'fresh schematic pin map differs from exact95')
b=k.LoadBoard(str(B));b.BuildConnectivity();conn=b.GetConnectivity();netpads=collections.defaultdict(set);reps={};actual={}
for p in b.GetPads():
    if not p.GetNumber():continue
    key=p.GetParentFootprint().GetReference(),p.GetNumber();n=p.GetNetname();require(exp[key]==n,('native pad differs',key,n));actual[key]=n;netpads[n].add(p.m_Uuid.AsString());reps[n]=p
require(actual==exp and len(exp)==(1054 if harness else 1056) and len(netpads)==(321 if harness else 322),'native identity count')
for n,p in reps.items():require(netpads[n]=={q.m_Uuid.AsString() for q in conn.GetConnectedItems(p) if q.GetClass()=='PAD' and q.GetNumber()},('native physical island split/short',n))
r=get('register.json');par=get('partitions.json');require(r['board_sha256']==sha(B) and par['film_sha256']==r['films_sha256']=={p.name:sha(p) for p in (W/'films').iterdir()},'fresh plot identity');require(par['components']==(partitions(exp) if harness else json.load(gzip.open(ROOT/'review/exact95/native/partitions.json.gz'))['components']),'fresh all-pin plotted partitions differ');n=len(files(W/'films',len(r['stack']['layers'])))
if n==8:require(r['size_eligible_8L'],'eight layers not eligible: must satisfy BOTH unrounded board area limits')
f=get('features.json');p=get('process.json');require(not f['issues'] and not p['mismatches'] and p['board_sha256']==sha(B) and all(s['below_0p66']==0 for s in p['stencil'].values()) and p['registered_drills']==sum(r['drills'].values()),'hole/paste/POFV registration')
fit=get('fit.json');require(not fit['objections'] and fit['underside']['cm5_bounds_loaded'] and fit['underside']['stack_nominal_mm']==4,'fit obstructions / incorrect module model')
panel,=get('panel.json');require(panel['sha256']==sha(B) and abs(panel['actual_area_mm2']-r['outline']['dielectric_mm2'])<1e-7,'panel/board mismatch')
print(json.dumps(dict(board_sha256=sha(B),stack=r['stack']['name'],copper_layers=n,pure_named_islands=len(par['components']),numbered_identities=len(exp),native_pcb_and_xml_pin_agreement=True,drills=r['drills'],outline=r['outline'],size_eligible_8L=r['size_eligible_8L'],erc_warning_identities=sum(e.values()),registered_plot_set=r['films_sha256'],inspection_only=True,release=False,holds='Requires real fitted collision/support & service review; no load/SI/thermal/cost/vendor or safety qualification from gate.'),indent=2))
