"""Independent expected pin contract from frozen baseline + stand-alone cells and explicit splice changes. Compare merged netlist and every numbered copper land. Writes CAM oracle CSV."""
from pathlib import Path
import csv,subprocess,sys,xml.etree.ElementTree as E,hashlib
import pcbnew as k
D=Path(__file__).resolve().parent;R=D.parents[1];H=R/'hardware';sys.path.insert(0,str(R/'manufacturing/size25'));import population as pop
W=Path(sys.argv[1]);base=H/'size25-six/tidyboard.kicad_pcb';assert pop.board_sha(base)==pop.HARNESS
exp={(r['assembled_ref'],r['pad']):r['assembled_pcb_net'] for r in pop.pins(base)}
for n,ps in [('RUN_IN','Q301.2 U301.4 C303.1'),('FIVE_IN','U500.4 C501.1'),('TO_R916','R916.1'),('MOTOR_CABLE','J800.2')]:
 for p in ps.split():key=tuple(p.split('.'));assert key in exp;exp[key]=n
names={'HOST_3V3':'+3V3','GPIO22_ARM':'GPIO22','RUN_OUT':'+PACK_PROTECTED','FIVE_OUT':'+5V','SERVO12_C911':'SERVO_12V_SW','MOTOR_MON':'PARK_PROOF'}
def xml(sch):
 dest=W/(sch.stem+'.xml');subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(dest),str(sch)],check=True);return {(node.get('ref'),node.get('pin')):n.get('name') for n in E.parse(dest).findall('./nets/net') for node in n}
for p in [H/'mobile7-maincut/maincut.kicad_sch',H/'mobile-motor/cell/motor.kicad_sch']:
 for key,n in xml(p).items():assert key not in exp;exp[key]=names.get(n,n)
exp.update({('Q945','1'):'MOT_BLOCK',('Q945','2'):'GND',('Q945','3'):'MFAULT_N',('R938','1'):'G9_AON5',('R938','2'):'PARK_EXC',('J945','1'):'PARK_EXC',('J945','2'):'PARK_PROOF'})
variant=sys.argv[2] if len(sys.argv)>2 else 'mobile7-candidate';assert variant in ('mobile7-candidate','mobile7-local')
if variant=='mobile7-local':
 # Independent datasheet pin contract: no conductive alias from force rails to Kelvin taps in the artwork.
 for pin in range(1,21):del exp['U941',str(pin)]
 for r,ns in [('U941',('unconnected-(U941-NC-Pad1)','U941_KP','U941_KN','GND','G9_AON5','GND','GND','FIVE_I')),('R936',('FIVE_IN','U941_KP','U941_KN','+5V'))]:
  for i,n in enumerate(ns,1):exp[r,str(i)]=n
bp=H/variant/'tidyboard.kicad_pcb';native={}
board=k.LoadBoard(str(bp))
for f in board.GetFootprints():
 for p in f.Pads():
  if p.GetNumber():native[(f.GetReference(),p.GetNumber())]=p.GetNetname()
s=xml(bp.with_suffix('.kicad_sch'));s={k:v.replace('/','{slash}') if v.startswith('unconnected-(') else v for k,v in s.items()};assert exp==native,[(i,exp.get(i),native.get(i)) for i in exp.keys()|native.keys() if exp.get(i)!=native.get(i)][:12];assert exp==s,[(i,exp.get(i),s.get(i)) for i in exp.keys()|s.keys() if exp.get(i)!=s.get(i)][:12]
with (W/'pins.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['assembled_ref','pad','assembled_pcb_net']);w.writerows([*k,n] for k,n in sorted(exp.items()))
print(hashlib.sha256(bp.read_bytes()).hexdigest(),len(exp),'pin identities; frozen splice contract == sibling + candidate schematic == actual lands')
