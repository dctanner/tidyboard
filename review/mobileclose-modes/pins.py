"""Construct witness from DONOR XML + explicit circuit change, not from artwork."""
from pathlib import Path
import xml.etree.ElementTree as E,csv,sys,subprocess
import pcbnew as k
from design import parts
D=Path(__file__).resolve().parent;H=D.parents[1]/'hardware';W=Path(sys.argv[1]);name='mobileclose-modes';
def xml(p):
 path=W/(p+'.xml');subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(path),str(H/p/'tidyboard.kicad_sch')],check=True);return {(q.get('ref'),q.get('pin')):(n.get('name').replace('/','{slash}') if n.get('name').startswith('unconnected-(') else n.get('name')) for n in E.parse(path).findall('./nets/net') for q in n}
exp=xml('pragmatic-fit');exp.update({('U930','2'):'MC_CURRENT',('U905','3'):'SUP_PG',('U905','4'):'SUP_OUT_DIV'});
for p in parts:
 for num,s,n,typ in p.pins:assert (p.ref,num) not in exp;exp[p.ref,num]=n or f'unconnected-({p.ref}-{s}-Pad{num})'
actual=xml(name);b=k.LoadBoard(str(H/name/'tidyboard.kicad_pcb'));native={(f.GetReference(),p.GetNumber()):p.GetNetname() for f in b.GetFootprints() for p in f.Pads() if p.GetNumber() and p.GetNetname()};
for target in (actual,native):assert target==exp,[(p,target.get(p),exp.get(p)) for p in target.keys()|exp.keys() if target.get(p)!=exp.get(p)][:10]
with (W/'pins.csv').open('w') as o:w=csv.writer(o);w.writerow(['assembled_ref','pad','assembled_pcb_net']);w.writerows([*p,n] for p,n in sorted(exp.items()))
print(len(exp),'pin identities: complete donor + explicit ECO = new XML = native')
