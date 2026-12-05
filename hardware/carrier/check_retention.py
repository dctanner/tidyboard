#!/usr/bin/env python3
"""Independent carrier-only preservation audit; supply native DRC JSON from this board."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import pcbnew as pcb

ROOT = Path(__file__).resolve().parent
UP = ROOT.parents[1] / 'vendor/argo-v2/KiCad'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('drc', type=Path)
args = parser.parse_args()
report = json.loads(args.drc.read_text())
assert not report['unconnected_items'] and not report['schematic_parity'], 'native opens or unmatched PCB/schematic'
b = pcb.LoadBoard(str(ROOT/'carrier.kicad_pcb'))
o = pcb.LoadBoard(str(UP/'argo-v2.kicad_pcb'))
with tempfile.TemporaryDirectory() as tmp:
    nets = []
    for f in (UP/'argo-v2.kicad_sch', ROOT/'carrier.kicad_sch'):
        path = Path(tmp)/(f.stem+'.xml')
        subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', str(path), str(f)], check=True)
        nets.append(ET.parse(path))

rename = {'PCIe':'J101', 'FAN':'J102', 'I2C':'J103', 'SD-CARD':'J104', 'SPI':'J105'}
up_parts = {c.get('ref'):c.findtext('value') for c in nets[0].findall('.//components/comp')
            if c.get('ref') != '?' and (c.find('sheetpath').get('names') in ('/IO/', '/CM4/5 Connector/') or c.get('ref') == 'PCIe')}
parts = {c.get('ref'):c.findtext('value') for c in nets[1].findall('.//components/comp')}
assert parts == {rename.get(r,r):v for r,v in up_parts.items()} | {'C82':'100nF'}
assert {f.GetReference() for f in b.GetFootprints()} == set(parts)|{'MODULE1'}

# Compare original PCB electrical intent per individual pad. Empty source nets are preserved as
# NC, except the five required IMU ground straps. Repeated HDMI shield contacts are one net.
net_rename = {'$1N12751':'Net-(LED1--)', '$1N12706':'Net-(U16-Y)', '$4N5235':'Net-(HDMI1-+5V)',
              '$4N37129':'Net-(U23-CS)', '$1N10774':'Net-(U14--)'}
pinfix = {('J102','1'):'+5V',('U24','4'):'LIS3_C1',
          **{(r,p):'GND' for r,ns in [('U24','2 12'),('U23','1 2 3')] for p in ns.split()}}
all_pads = []
critical = {'CN1','CN2','MODULE1','HDMI1','J101','J104','J105','J102','U23','U24','SW2','SW3'}
for r in list(up_parts)+['MODULE1']:
    ref=rename.get(r,r); f=b.FindFootprintByReference(ref); orig=o.FindFootprintByReference(r)
    if ref in critical:
        assert f.GetPosition()==orig.GetPosition() and f.GetOrientationDegrees()==orig.GetOrientationDegrees() and f.GetLayer()==orig.GetLayer(), ref
    original = defaultdict(set)
    for d in orig.Pads(): original[d.GetNumber()].add(d.GetNetname())
    assert Counter(d.GetNumber() for d in orig.Pads())==Counter(d.GetNumber() for d in f.Pads()), ref
    for d in f.Pads():
        n=d.GetNumber(); current=d.GetNetname(); all_pads.append(d)
        expected = original[n] - {''}
        assert len(expected)<=1, (ref,n,expected)
        old = next(iter(expected),''); net=pinfix.get((ref,n),net_rename.get(old,old))
        if ref=='CN1' and old in ('SDA0','SCL0','ID_SD','ID_SC','CAM_GPIO0','CAM_GPIO1') or ref=='CN2' and old.startswith('MIPI'): net=''
        assert ('' if current.startswith('unconnected-') else current)==net, (ref,n,current,net)
        if ref in critical and ref!='MODULE1':
            assert d.GetPosition() in [q.GetPosition() for q in orig.Pads() if q.GetNumber()==n],(ref,n)

holes=list(b.FindFootprintByReference('MODULE1').Pads())
assert len(holes)==4 and all(d.GetAttribute()==pcb.PAD_ATTRIB_NPTH and d.GetDrillSize().x==2700000 for d in holes)
assert {(d.GetPosition().x,d.GetPosition().y) for d in holes}=={(x,y) for x in (125616000,173616000) for y in (91966000,124966000)}
uid=lambda t:t.m_Uuid.AsString()
def copper(t):
    ends=(tuple(t.GetStart()),tuple(t.GetEnd()))
    return (t.GetClass(), tuple(t.GetLayerSet().Seq()), ends,
            tuple(t.GetMid()) if isinstance(t,pcb.PCB_ARC) else None,
            (t.GetWidth(pcb.F_Cu),t.GetDrillValue()) if isinstance(t,pcb.PCB_VIA) else t.GetWidth())

tracks={uid(t):t for t in b.GetTracks()}
keep_data = set('GPIO18 GPIO19 GPIO20 GPIO21 GPIO24 GPIO25 GPIO27 SD_CLK SD_CMD SD_DAT0 SD_DAT1 SD_DAT2 SD_DAT3 SD_PWR SD_PWR_ON LED_NACT LED_NPWR NRPIBOOT PWR_BUTTON TACHO FAN_PWM'.split()) | set(net_rename)
shared={'+3V3':83, '+5V':17, 'GND':363, 'GPIO2':43, 'GPIO3':52}
matched=Counter(); total=0; vendor_ids=set()
for t in o.GetTracks():
    old=t.GetNetname(); item=tracks.get(uid(t)); vendor_ids.add(uid(t)); same=(item is not None and copper(item)==copper(t) and item.GetNetname()==net_rename.get(old,old))
    if old in keep_data or old.startswith(('HDMI0_','PCIE_')):
        assert same,(old,uid(t)); total+=1
    elif old in shared and same: matched[old]+=1
assert dict(matched)==shared,matched
z={uid(k):(k.GetNetname(),tuple(k.GetLayerSet().Seq()),str(k.Outline().Format())) for k in b.Zones()}
assert len(z)==10
for k in o.Zones():
    if k.GetNetname()=='GND' or (k.GetNetname()=='+5V' and (k.IsOnLayer(pcb.B_Cu) or k.IsOnLayer(pcb.In3_Cu))) or (k.GetNetname()=='+3V3' and k.IsOnLayer(pcb.B_Cu)):
        assert z[uid(k)]==(k.GetNetname(),tuple(k.GetLayerSet().Seq()),str(k.Outline().Format()))
board_text=(ROOT/'carrier.kicad_pcb').read_text();stack=board_text.split('(stackup',1)[1].split('(dielectric_constraints yes)',1)[0]
assert re.findall(r'\(type "copper"\)\s*\(thickness ([\d.]+)\)',stack)==['0.035','0.0152','0.0152','0.0152','0.0152','0.035']
assert re.findall(r'\(type "(?:prepreg|core)"\)\s*\(thickness ([\d.]+)\)',stack)==['0.0994','0.55','0.1088','0.55','0.0994']
assert b.GetCopperLayerCount()==6
members={uid(t) for t in next(g for g in b.Groups() if g.GetName()=='Argo retained carrier').GetItems()}
assert members==set(tracks)|set(z)|{uid(f) for f in b.GetFootprints()}
project=json.loads((ROOT/'carrier.kicad_pro').read_text())
assert not project['board']['design_settings']['drc_exclusions'] and not project['erc']['erc_exclusions']
# KiCad reports tiny imported arcs terminating entirely inside pads/vias as dangling. Check
# both anchor centres are inside *other* same-net copper on the actual layer, not merely near.
items=list(tracks.values())+all_pads
warnings=0; overlaps=[]
for issue in report['violations']:
    typ=issue['type']
    if typ=='courtyards_overlap':
        pair=sorted(i['description'] for i in issue['items']);assert pair==['Footprint CN2','Footprint J101'],pair;overlaps.append(pair);continue
    assert typ=='track_dangling',issue
    t=tracks[issue['items'][0]['uuid']];assert isinstance(t,pcb.PCB_ARC) and uid(t) in vendor_ids
    other=[k for k in items if uid(k)!=uid(t) and k.GetNetname()==t.GetNetname() and k.IsOnLayer(t.GetLayer())]
    for pt in (t.GetStart(),t.GetEnd()): assert any(k.GetEffectiveShape(t.GetLayer()).Collide(pt) for k in other),(uid(t),tuple(pt))
    warnings+=1
print(f'PASS preservation: {len(up_parts)} upstream electrical parts; mechanical CM5 + C82; {total} original dedicated primitives and {sum(matched.values())} original shared primitives; 10 source zone outlines; all {len(members)} group members; zero opens/parity.')
print(f'Physical inspection: {warnings} native dangling diagnostics have both endpoints inside same-net copper; {len(overlaps)} unresolved native courtyard overlap(s). NOT fabrication clearance.')
