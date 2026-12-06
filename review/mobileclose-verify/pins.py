"""Construct witness from DONOR XML + explicit circuit change, not from artwork."""
from pathlib import Path
import xml.etree.ElementTree as E,csv,sys,subprocess
import pcbnew as k
from seam_design import parts
D=Path(__file__).resolve().parent;H=D.parents[1]/'hardware';W=Path(sys.argv[1]);name='mobileclose-verify';
def xml(p):
 path=W/(p+'.xml');subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(path),str(H/p/'tidyboard.kicad_sch')],check=True);return {(q.get('ref'),q.get('pin')):(n.get('name').replace('/','{slash}') if n.get('name').startswith('unconnected-(') else n.get('name')) for n in E.parse(path).findall('./nets/net') for q in n}
exp=xml('pragmatic-fit');exp.update({('U930','2'):'MC_CURRENT',('U905','3'):'SUP_PG',('U905','4'):'SUP_OUT_DIV'});
exp['U500','4']='CORE5_SRC'
for pin in '589':exp['U635',pin]='HOST5_SRC'
for j,raw,load,a0 in [(970,'CORE5_SRC','+5V','GND'),(971,'HOST5_SRC','HOST5_REG','G9_AON5')]:
 u,r,c=[s+str(j) for s in 'URC'];kp,kn=['KPLUS'+str(j),'KMINUS'+str(j)];changes={r:[raw,kp,kn,load],u:['GND',a0,'unconnected-('+u+'-ALERT-Pad3)','SAF_SDA','SAF_SCL','G9_AON5','GND',load,kn,kp],c:['G9_AON5','GND']}
 for ref,ns in changes.items():
  for i,n in enumerate(ns,1):assert (ref,str(i)) not in exp;exp[ref,str(i)]=n
for p in parts:
 for num,s,n,typ in p.pins:assert (p.ref,num) not in exp;exp[p.ref,num]=n or f'unconnected-({p.ref}-{s}-Pad{num})'
actual=xml(name);b=k.LoadBoard(str(H/name/'tidyboard.kicad_pcb'));native={(f.GetReference(),p.GetNumber()):p.GetNetname() for f in b.GetFootprints() for p in f.Pads() if p.GetNumber() and p.GetNetname()};
for target in (actual,native):assert target==exp,[(p,target.get(p),exp.get(p)) for p in target.keys()|exp.keys() if target.get(p)!=exp.get(p)][:10]
with (W/'pins.csv').open('w') as o:w=csv.writer(o);w.writerow(['assembled_ref','pad','assembled_pcb_net']);w.writerows([*p,n] for p,n in sorted(exp.items()))
print(len(exp),'pin identities: complete donor + explicit ECO = new XML = native')
