#!/usr/bin/env python3
"""Run with the KiCad 10 Python/CLI environment. Does not change native source."""
import argparse
import csv
import os
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import pcbnew as pcb

HERE = Path(__file__).resolve().parent
os.chdir(HERE)
parser = argparse.ArgumentParser()
parser.add_argument('--csv', type=Path, help='write complete connector pad map')
args = parser.parse_args()
with tempfile.TemporaryDirectory() as tmp:
    xml = Path(tmp)/'carrier.xml'
    subprocess.run([os.environ.get('KICAD_CLI', 'kicad-cli'), 'sch', 'export', 'netlist',
                    '--format', 'kicadxml', '-o', str(xml), 'carrier.kicad_sch'], check=True)
    schematic = ET.parse(xml)
net = {(p.get('ref'), p.get('pin')): n.get('name') for n in schematic.findall('.//nets/net') for p in n}
board = pcb.LoadBoard('carrier.kicad_pcb')
old = pcb.LoadBoard('../../vendor/argo-v2/KiCad/argo-v2.kicad_pcb')
expect = {'CN1': {'+5V':[57,58,59,60,61,62], '+3V3':[39,42,43], 'GPIO14':[73],
          'GPIO15':[75], 'GPIO17':[25]},
          'CN2': {'USB30_D_N':[18], 'USB30_D_P':[17], 'USB30_RX_N':[14], 'USB30_RX_P':[15],
          'USB30_TX_N':[20], 'USB30_TX_P':[21], 'USB31_D_N':[68], 'USB31_D_P':[69],
          'USB31_RX_N':[72], 'USB31_RX_P':[71], 'USB31_TX_N':[66], 'USB31_TX_P':[65],
          'VBUS_EN':[95], 'USB2_P':[98], 'USB2_N':[99]}}
rows = []
for ref, nets in expect.items():
    fp = board.FindFootprintByReference(ref)
    for name, pins in nets.items():
        assert {p for (r,p),n in net.items() if r==ref and n==name} == {str(p) for p in pins}, (ref,name)
    for p in sorted(fp.Pads(), key=lambda p:int(p.GetNumber())):
        i = int(p.GetNumber()); name = net[(ref,str(i))]
        assert name == p.GetNetname(), (ref,i,name,p.GetNetname())
        cm = (2*i if i <= 50 else 201-2*i) + (100 if ref=='CN2' else 0)
        rows.append((ref, i, cm, name, f'{pcb.ToMM(p.GetPosition().x):.6f}', f'{pcb.ToMM(p.GetPosition().y):.6f}'))
assert len(rows)==200
assert sorted(row[2] for row in rows)==list(range(1,201))
assert net['C82','2']==net['U24','4']=='LIS3_C1' and net['U24','2']==net['U24','12']=='GND'
for disallowed in ('MIPI','BAT+','VSYS','VUSB','VBUS','REGN','VREF','CAM_GPIO'):
    assert not any(n==disallowed or n.startswith(disallowed) and disallowed in ('MIPI','CAM_GPIO') for n in net.values()), disallowed
for ref in ('DPHY1','DPHY2','PWR','USB-C3.0','CN6','U9','U12','U13','U20','U21','U22'):
    assert not board.FindFootprintByReference(ref) and not any(r==ref for r,_ in net), ref
assert board.GetCopperLayerCount()==6

def hs(b):
    return {t.m_Uuid.AsString():(t.GetClass(), t.GetNetname(), t.GetLayer(), (t.GetWidth(pcb.F_Cu), t.GetDrillValue()) if isinstance(t, pcb.PCB_VIA) else t.GetWidth(), str(t.GetStart()), str(t.GetEnd()), str(t.GetMid()) if isinstance(t,pcb.PCB_ARC) else None)
            for t in b.GetTracks() if t.GetNetname().startswith(('PCIE_','HDMI0_'))}
a,b = hs(old),hs(board)
assert a==b and a, f'PCIe / HDMI tracks changed: {len(a)}, {len(b)}'
if args.csv:
    with args.csv.open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(('connector','footprint_pad','cm5_module_pin','net','pcb_x_mm','pcb_y_mm'));w.writerows(rows)
print(f'PASS: 200 module pads match schematic and PCB; {len(a)} PCIe/HDMI route primitives unchanged; six layers; retired circuits absent.')
