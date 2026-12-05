#!/usr/bin/env python3
"""Recheck saved sources; do not regenerate geometry. Writes only to guard/.work and checks/."""
from design import root
import os,subprocess as sp,xml.etree.ElementTree as ET,collections,csv,importlib.util,sys
import pcbnew as k
os.chdir(root);w=root/'.work';w.mkdir(exist_ok=True);cli=os.environ.get('KICAD_CLI','kicad-cli')
def run(*args):sp.run([cli,*args],check=True)
run('sch','erc','--exit-code-violations','-o','checks/erc.rpt','guard.kicad_sch');run('pcb','drc','--schematic-parity','--exit-code-violations','-o','checks/drc.rpt','guard.kicad_pcb');run('sch','export','netlist','--format','kicadxml','-o','.work/check.xml','guard.kicad_sch')
xml=ET.parse(w/'check.xml');expected={(n.get('ref'),n.get('pin')):net.get('name') for net in xml.findall('./nets/net') for n in net};b=k.LoadBoard('guard.kicad_pcb');actual={};rows=[]
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNumber():
            key=(fp.GetReference(),p.GetNumber());v=p.GetNetname();assert key not in actual or actual[key]==v;actual[key]=v;rows.append([*key,v,p.GetPosition().x/1e6,p.GetPosition().y/1e6])
assert expected==actual,(expected.items()^actual.items());
for n,pins in {'+PACK_PROTECTED':'TP900.1 Q900.3 U900.1 R904.1 R907.1','PACK_RUN':'Q900.2 TP902.1','+12V_SERVO':'TP903.1 U905.5','SERVO_12V_SW':'TP904.1 U905.6 C911.1 R921.1 D902.1','GND':'TP901.1 U905.8 C911.2 R921.2 D902.2','G9_CLEAR':'U903.1 U902.2 U902.14 U904.2 R906.2','G9_WARN_OK':'U903.13 U903.2 U902.1','G9_SHED':'U903.8 Q902.1 Q903.1 R912.1','G9_CORE_OFF':'U903.6 Q904.1','G9_EN12':'Q903.3 Q904.3 U905.1 R916.2 R917.1','POWER_LOW_N':'TP905.1 Q902.3 R915.2','HOST_3V3':'TP907.1 R915.1','SERVO_ENABLE':'TP906.1 R916.1','G9_ILM':'U905.9 R918.1','G9_OCT':'U905.10 C908.1','G9_DELAY':'U902.8 C905.1 R912.2 D900.2'}.items():
    for p in pins.split():assert actual[tuple(p.split('.'))]==n,p
with open('checks/pads.csv','w') as f:
    c=csv.writer(f,lineterminator='\n');c.writerow(['Reference','Pad','Net','X mm','Y mm']);c.writerows(sorted(rows))
run('sch','export','pdf','-o','.work/check.pdf','guard.kicad_sch');sp.run([sys.executable,'tools/bounds.py'],check=True)
spec=importlib.util.spec_from_file_location('guard_service',root/'attachments/guard-poweroff.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
class Fake:
    def __init__(self,levels,events):self.levels=iter(levels);self.events=events
    def get_value(self,offset):assert offset==23;return next(self.levels)
    def wait_edge_events(self,timeout):return self.events
    def read_edge_events(self):return [True]
for levels,edge,reason in [([0],False,'low at startup'),([1],True,'falling edge'),([1,0],False,'low')]:
    calls=[];mod.monitor(Fake(levels,edge),23,0,calls.append);assert calls==[reason]
x=f'{len(list(b.GetFootprints()))} footprints; {len(rows)} numbered physical lands, {len(actual)} ref.pin assignments agree; {len(set(actual.values()))} nets (including NC); {sum(a.GetClass()=="PCB_TRACK" for a in b.GetTracks())} segments; {sum(a.GetClass()=="PCB_VIA" for a in b.GetTracks())} vias; {len(list(b.Zones()))} zones. Three mock warning paths passed.';print(x);(root/'checks/parity.txt').write_text(x+'\n')
