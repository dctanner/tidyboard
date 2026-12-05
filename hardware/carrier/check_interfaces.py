#!/usr/bin/env python3
"""Audit the 200 mapped contacts, real Gerbers/holes, and native ERC/DRC. No source writes.
Shapely may live in a separate interpreter (CAM_PYTHON). Optional independent official board.
"""
import argparse, collections, csv, hashlib, io, json, os, re, subprocess, sys
from pathlib import Path
import xml.etree.ElementTree as ET
import pcbnew as p

HERE=Path(__file__).resolve().parent
os.chdir(HERE)
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--official',type=Path,help='CM5IO rev2 CM5IO.kicad_pcb extracted from RP-008099-DD-1')
parser.add_argument('--csv',type=Path,help='write a fresh copy of the physical port map')
args=parser.parse_args()
work=HERE/'.work'/'check';work.mkdir(parents=True,exist_ok=True)
def cli(*args):subprocess.run([os.environ.get('KICAD_CLI','kicad-cli'),*map(str,args)],check=True)
xml=work/'carrier.xml';cli('sch','export','netlist','--format','kicadxml','-o',xml,'carrier.kicad_sch')
ns=ET.parse(xml);by_pin={(node.get('ref'),int(node.get('pin'))):n.get('name') for n in ns.findall('.//nets/net') for node in n}
base=list(csv.DictReader(io.StringIO(subprocess.check_output(['git','show','02f4280:hardware/carrier/cm5-pads.csv']).decode())))
b=p.LoadBoard('carrier.kicad_pcb');assert b.GetCopperLayerCount()==6 and {f.GetReference() for f in b.GetFootprints()}=={'CN1','CN2','MODULE1'}
if args.official:
    assert hashlib.sha256(args.official.read_bytes()).hexdigest()=='728ec772d1bdf6ff2c9f7a81fd8ff00164c894d002221f522f627ae3f8945026'
    official=p.LoadBoard(str(args.official));m=official.FindFootprintByReference('Module1')
assert len(by_pin)==len(base)==200
for row in base:
    r,i=row['connector'],int(row['footprint_pad']);n=row['net'];mp=(2*i if i<=50 else 201-2*i)+(100 if r=='CN2' else 0)
    f=b.FindFootprintByReference(r);pd=f.FindPadByNumber(str(i));assert f.GetLayer()==p.B_Cu and by_pin[r,i]==pd.GetNetname()==n and mp==int(row['cm5_module_pin'])
    assert pd.GetSize()==p.VECTOR2I(200000,700000) and f.GetValue()=='DF40HC(3.0)-100DS-0.4V(51)'
    x=156916000-400000*((i-1) if i<=50 else (100-i));y=(125466000 if r=='CN1' else 91466000)+(1540000 if i>50 else -1540000)
    assert pd.GetPosition()==p.VECTOR2I(x,y),(r,i)
    if args.official:
        a=m.FindPadByNumber(str(mp));assert a.GetPosition()+p.VECTOR2I(-70534000,52116000)==p.VECTOR2I(y,x)
        # Official board labels are functional, not our flat pad numbers. Match all
        # named signals (including P/N and direction), allowing only explicit aliases.
        q=a.GetNetname().split('/')[-1];assert (n=='GND')==(q=='GND')
        if not n.startswith('unconnected-'):
            alias={'LED_NPWR':'nPWR_LED','LED_NACT':'Net-(Module1A-LED_nACT)','PWR_BUTTON':'PWR_BUT','FAN_PWM':'PWM','PCIE_NRESET':'PCIE_nRST','USB_OTG_ID':'USBOTG','+3V3':'GPIO_VREF' if mp==78 else '+3.3v'}
            wanted=alias.get(n,n).replace('USB30_','USB3-0-').replace('USB31_','USB3-1-')
            if wanted.startswith('HDMI'):wanted=wanted.replace('_TX','_D').replace('_CLK','_CK')
            if n in ('SD_DAT4','SD_DAT5','SD_DAT6','SD_DAT7'):wanted=f'unconnected-(Module1A-{n}-Pad{mp})'
            assert q.lower()==wanted.lower(),(mp,n,q,wanted)
    row['pcb_x_mm'],row['pcb_y_mm']=f'{x/1e6:.6f}',f'{y/1e6:.6f}'
buf=io.StringIO();out=csv.DictWriter(buf,fieldnames=base[0],lineterminator='\n');out.writeheader();out.writerows(base)
assert buf.getvalue()==Path('cm5-pads.csv').read_text()
if args.csv:args.csv.write_text(buf.getvalue())
assert len({(r['net']) for r in base})==143
for ref,n,pins in [('CN1','GPIO14',[73]),('CN1','GPIO15',[75]),('CN1','GPIO17',[25]),('CN1','+5V',list(range(57,63))),('CN1','+3V3',[39,42,43]),('CN2','VBUS_EN',[95]),('CN2','USB30_D_P',[17]),('CN2','USB30_D_N',[18]),('CN2','USB31_D_P',[69]),('CN2','USB31_D_N',[68])]:
    assert sorted(i for (r,i),s in by_pin.items() if r==ref and s==n)==pins
# Guard handoff: verify topological availability, not just a pin-name lookup.
for name,padno in [('GPIO23',77),('GPIO22',23),('GPIO17',25),('GPIO27',24)]:
    assert [k for k,v in by_pin.items() if v==name]==[('CN1',padno)]
    assert not any(t.GetNetname()==name for t in b.GetTracks())
assert collections.Counter(pd.GetNetname() for pd in b.GetTracks() if isinstance(pd,p.PCB_VIA))=={'GND':51,'+5V':6}
assert {(z.GetLayer(),z.GetNetname()) for z in b.Zones()}=={(p.In1_Cu,'GND'),(p.In4_Cu,'GND'),(p.In3_Cu,'+5V')}
assert all(pd.GetAttribute()==p.PAD_ATTRIB_NPTH and pd.GetDrillSize()==p.VECTOR2I(2700000,2700000) for pd in b.FindFootprintByReference('MODULE1').Pads())
j=json.loads(Path('carrier.kicad_pro').read_text());orig=json.loads(subprocess.check_output(['git','show','02f4280:hardware/carrier/carrier.kicad_pro']));ds=j['board']['design_settings']
assert ds['rule_severities']==orig['board']['design_settings']['rule_severities'] and j['erc']==orig['erc'] and not ds['drc_exclusions'] and not j['erc']['erc_exclusions']
assert ds['rules']['min_track_width']>=.20 and ds['rules']['min_clearance']>=.20
cli('sch','erc','--format','json','-o',work/'erc.json','carrier.kicad_sch');erc=json.loads((work/'erc.json').read_text());erc=[v for s in erc['sheets'] for v in s['violations']];assert collections.Counter((v['type'],v['severity']) for v in erc)=={('isolated_pin_label','warning'):96}
cli('pcb','drc','--refill-zones','--schematic-parity','--exit-code-violations','--format','json','-o',work/'drc.json','carrier.kicad_pcb');drc=json.loads((work/'drc.json').read_text());assert not any(drc[k] for k in ('violations','schematic_parity','unconnected_items'))
cam=work/'cam';cam.mkdir(exist_ok=True);cli('pcb','export','gerbers','--layers','F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,B.Paste,B.Mask,Edge.Cuts','-o',cam,'carrier.kicad_pcb');cli('pcb','export','drill','--excellon-separate-th','-o',cam,'carrier.kicad_pcb');subprocess.run([os.environ.get('CAM_PYTHON',sys.executable),'audit_cam.py',str(cam)],check=True)
print(f'PASS: 200 baseline pin identities unchanged; {len(erc)} documented isolated-terminal warnings only, 0 ERC errors; 0 DRC findings/opens/parity.' + (' Official geometry crosscheck PASS.' if args.official else ''))
