#!/usr/bin/env python3
"""Check committed CAD, not generator inputs. Usage: python3 tools/check.py OUTDIR."""
import math, subprocess, sys, xml.etree.ElementTree as ET
from pathlib import Path
import pcbnew as k
root=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=True)
def run(*args):subprocess.run(['kicad-cli',*map(str,args)],cwd=root,check=True)
run('version');run('sch','erc','--exit-code-violations','-o',out/'erc.rpt','servo.kicad_sch');run('pcb','drc','--schematic-parity','--exit-code-violations','-o',out/'drc.rpt','servo.kicad_pcb');run('sch','export','netlist','--format','kicadxml','-o',out/'servo.xml','servo.kicad_sch')
# Independent pad-level interface contract. NCs on pin 1 of the two TI gates.
expected={
'GND':'TP804.1 J800.1 U800.3 U801.3 U802.3 R803.2 R804.2 C800.2 C801.2 C802.2 C803.2 D801.2',
'SERVO_12V_SW':'TP803.1 J800.2 U802.2 C802.1',
'HOST_3V3':'TP800.1 U800.5 U801.5 C800.1 C801.1 R800.1',
'UART_SERVO_TX':'TP801.1 U800.2 R800.2','UART_SERVO_RX':'TP802.1 U801.4',
'SERVO_DATA':'J800.3 U801.2 R801.2 R802.2 R804.1 D801.1','OD_SINK':'U800.4 R801.1',
'BIAS_3V3':'U802.1 C803.1 R803.1 D800.2','BIAS_K':'D800.1 R802.1',
'unconnected-(U800-NC-Pad1)':'U800.1','unconnected-(U801-NC-Pad1)':'U801.1'}
expected={n:set(v.split()) for n,v in expected.items()};actual={n.get('name').lstrip('/'): {e.get('ref')+'.'+e.get('pin') for e in n.findall('node')} for n in ET.parse(out/'servo.xml').findall('.//nets/net')}
if actual!=expected:raise ValueError(f'exported schematic differs from contract: {actual}')
b=k.LoadBoard(str(root/'servo.kicad_pcb'));board={}
for f in b.GetFootprints():
 for p in f.Pads():board.setdefault(p.GetNetname().lstrip('/'),set()).add(f'{f.GetReference()}.{p.GetNumber()}')
if board!=expected:raise ValueError(f'PCB differs from contract: {board}')
# Require an uninterrupted, >=1.6-mm front route on both motor current paths.
def endpoint(r,p):
 xy=b.FindFootprintByReference(r).FindPadByNumber(p).GetPosition();return (xy.x,xy.y)
for net,src,dst in [('SERVO_12V_SW','TP803','2'),('GND','TP804','1')]:
 edges={}
 for t in b.GetTracks():
  if isinstance(t,k.PCB_VIA) or t.GetLayer()!=k.F_Cu or t.GetNetname()!='/'+net or t.GetWidth()<k.FromMM(1.6):continue
  a,c=tuple(t.GetStart()),tuple(t.GetEnd());edges.setdefault(a,[]).append(c);edges.setdefault(c,[]).append(a)
 start=endpoint(src,'1');goal=endpoint('J800',dst);seen=set();q=[(start,0)]
 while q:
  p,d=q.pop()
  if p==goal:print(f'{net}: dedicated F.Cu >=1.60 mm path {d/1e6:.2f} mm');break
  if p in seen:continue
  seen.add(p);q.extend((c,d+math.dist(p,c)) for c in edges.get(p,[]) if c not in seen)
 else:raise ValueError(net+' lacks a wide continuous forward/return path')
run('sch','export','pdf','-o',out/'servo.pdf','servo.kicad_sch');run('pcb','export','gerbers','--layers','F.Cu,B.Cu,F.Paste,B.Paste,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts','-o',out/'gerbers','servo.kicad_pcb');run('pcb','export','drill','-o',out/'drill','servo.kicad_pcb')
print(f'{len(list(b.GetFootprints()))} footprints, {len(expected)} exact schematic + board nets including NC; exports succeeded. No electrical qualification implied.')
