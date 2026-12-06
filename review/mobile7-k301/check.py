"""Inspect an independently generated fabric/DRC/BOM receipt; --release always refuses."""
import csv,sys,json,gzip,hashlib,collections,xml.etree.ElementTree as ET
from pathlib import Path
import pcbnew as k
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'manufacturing/assembly'));from audit import erc
sys.path.insert(0,str(R/'manufacturing/size25'));from population import partitions
if not __debug__:raise SystemExit('checks require assertions')
bp=Path(sys.argv[1]);W=Path(sys.argv[2]);base=R/'hardware/size25-six';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();load=lambda f:json.loads((W/f).read_text())
assert sha(base/'tidyboard.kicad_pcb')=='fc8a07c546285d876cad1a3d0f1eba0ed5c3009cfdfbfa03d3549a4eac1c081a';assert sha(bp)!=sha(base/'tidyboard.kicad_pcb')
for ext in ['.kicad_dru','.kicad_pro']:assert sha(bp.with_suffix(ext))==sha(base/('tidyboard'+ext))
b=k.LoadBoard(str(bp)); assert b.GetCopperLayerCount()==6 and b.FindFootprintByReference('F500') and not b.FindFootprintByReference('F201')
f=b.FindFootprintByReference('K301'); expected={'1':('/battery/COIL',163.09,187.45),'5':('GND',155.47,187.45),'2':('/battery/HARNESS_FUSED_POS',163.09,165.25),'4':('/battery/RUN',155.47,168.45),'3':('/battery/CHARGE_BAT',155.47,162.05)}
assert {p.GetNumber():(p.GetNetname(),p.GetPosition().x/1e6,p.GetPosition().y/1e6) for p in f.Pads()}==expected and all(p.GetDrillSize()==k.VECTOR2I(1300000,1300000) for p in f.Pads())
exp={(r['assembled_ref'],r['pad']):r['assembled_pcb_net'] for r in csv.DictReader((W/'expected.csv').open())};xml=ET.parse(W/'pins.xml');xm={(p.get('ref'),p.get('pin')):n.get('name').replace('/','{slash}') if n.get('name').startswith('unconnected-') else n.get('name') for n in xml.findall('.//nets/net') for p in n.findall('node')}
b.BuildConnectivity(); cx=b.GetConnectivity();native={};groups=collections.defaultdict(set);reprs={}
for pad in b.GetPads():
    if pad.GetNumber():
        n=pad.GetNetname();native[pad.GetParentFootprint().GetReference(),pad.GetNumber()]=n;groups[n].add(pad.m_Uuid.AsString());reprs[n]=pad
assert xm==native==exp and len(exp)==1054 and len(groups)==321
for n,p in reprs.items():assert groups[n]=={q.m_Uuid.AsString() for q in cx.GetConnectedItems(p) if q.GetClass()=='PAD' and q.GetNumber()}
reg=load('register.json');pt=load('partitions.json');assert sha(bp)==reg['board_sha256'] and reg['films_sha256']==pt['film_sha256']=={f.name:sha(f) for f in (W/'films').iterdir()} and pt['components']==partitions(exp) and not pt['padless_or_mislabelled_routes']
old=json.loads((R/'review/harness-fuse/proof/saved.json').read_text());
for v in ['saved','refill']:
    check=load(v+'.json');assert check['ignored_checks']==old['ignored_checks'] and not any(check[k] for k in ('violations','unconnected_items','schematic_parity'))
e=erc(load('erc.json'));assert e==erc(json.load(gzip.open(R/'review/harness-fuse/proof/erc.json.gz'))) and sum(e.values())==41
pros=load('process.json');assert not load('features.json')['issues'] and not pros['mismatches'] and pros['registered_drills']==sum(reg['drills'].values()) and all(r['below_0p66']==0 for r in pros['stencil'].values())
bom=list(csv.DictReader((W/'bom/bom-per-ref.csv').open())); bs={r['ref']:r for r in bom};oldbom={r['ref']:r for r in csv.DictReader((R/'review/harness-fuse/bom/bom-per-ref.csv').open())};assert set(oldbom)==set(bs) and {r for r in bs if bs[r]!=oldbom[r]}=={'R301','K301'} and bs['R301']['candidate_mpn']=='CRCW2010160RFKEFHP' and bs['K301']['candidate_mpn']=='G6RN-1-DC12'
print(json.dumps(dict(board=sha(bp),source_board=sha(base/'tidyboard.kicad_pcb'),stack_Cu=6,DRC_saved_refill=[0,0],opens_parity=[0,0],ERC_inherited_warnings=41,film_islands=len(groups),numbered_pins=len(exp),drills=reg['drills'],native_registered_pads=expected,process_issues=0,bom_changes=['K301','R301'],release=False),indent=2))
if '--release' in sys.argv:raise SystemExit('REFUSED: mixed-load NC life/inrush, dry NO, fault/timing, and system qualification unresolved')
