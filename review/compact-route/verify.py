"""Pad-by-pad independently qualified population for candidate-only screening.
Original HARNESS hash determines the expected identities; unknown board never
chooses its own pin list. Do not authorize procurement or energization.
"""
import sys,csv,json,collections,gzip,hashlib,xml.etree.ElementTree as ET
from pathlib import Path
import pcbnew as k
root=Path(__file__).resolve().parents[2];sys.path[:0]=[str(root/'manufacturing/size25'),str(root/'manufacturing/assembly')];from population import pins,partitions,HARNESS;from audit import erc
base,B,W=map(Path,sys.argv[1:]);h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();load=lambda n:json.loads((W/n).read_bytes());assert h(base)==HARNESS
for n in ('*.kicad_sch','*.kicad_dru','*.kicad_pro'):
 aa={p.name:h(p) for p in base.parent.glob(n)};bb={p.name:h(p) for p in B.parent.glob(n)};assert aa==bb
E={(p['assembled_ref'],p['pad']):p['assembled_pcb_net'] for p in pins(base)};xml=ET.parse(W/'pins.xml');assert {(p.get('ref'),p.get('pin')):n.get('name').replace('/','{slash}') if n.get('name').startswith('unconnected-') else n.get('name') for n in xml.findall('.//nets/net') for p in n.findall('node')}==E
b=k.LoadBoard(str(B));b.BuildConnectivity();c=b.GetConnectivity();native={};lands=collections.defaultdict(set);reps={}
for p in b.GetPads():
 if p.GetNumber():
  n=p.GetNetname();key=(p.GetParentFootprint().GetReference(),p.GetNumber());assert E[key]==n;native[key]=n;lands[n].add(p.m_Uuid.AsString());reps[n]=p
assert native==E and len(E)==1054 and len(reps)==321
for n,p in reps.items():assert {q.m_Uuid.AsString() for q in c.GetConnectedItems(p) if q.GetClass()=='PAD' and q.GetNumber()}==lands[n],('native physical island',n)
r=load('register.json');parts=load('partitions.json');assert r['board_sha256']==h(B) and r['films_sha256']==parts['film_sha256']=={p.name:h(p) for p in (W/'films').iterdir()};assert parts['components']==partitions(E)
for key in ['saved.json','refill.json']:
 j=load(key);assert not any(j[n] for n in ['violations','schematic_parity','unconnected_items']) and j['kicad_version']=='10.0.8'
ex=erc(json.load(gzip.open(root/'review/exact95/native/erc.json.gz')));assert erc(load('erc.json'))==ex and sum(ex.values())==41
fit=load('fit.json');f=load('features.json');p=load('process.json');pr=list(p['mismatches']);o=r['outline'];die=o['exact_CAM_arc_integral_mm2'];panel,=load('panel.json');assert abs(panel['actual_area_mm2']-o['dielectric_mm2'])<1e-7 and panel['sha256']==h(B) and p['board_sha256']==h(B);assert len(r['stack']['layers'])==6
print(json.dumps(dict(board_sha256=h(B),same_population_source=HARNESS,copper_layers=6,pure_named_islands=321,numbered_identities=1054,native_pcb_and_xml_pin_agreement=True,drills=r['drills'],registered_plot_set=r['films_sha256'],exact_CAM_arc_integral_mm2=die,native_conditions={'saved':0,'refill':0,'opens':0,'parity':0,'inherited_erc_warnings':41},features_issues=f['issues'],process_mismatches=pr,fit_objections=fit['objections'],release=False),indent=2))
