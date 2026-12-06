"""Check every untouched donor endpoint plus explicit independent force/Kelvin and ADC pin contract against joined schematic, native and subsequently etched physical partitions."""
import csv,sys,subprocess,xml.etree.ElementTree as ET,hashlib
from pathlib import Path
import pcbnew as k
W=Path(sys.argv[1]);H=Path(__file__).resolve().parents[2]/'hardware';mod='mobileclose-monitor';B=H/mod/'tidyboard.kicad_pcb';V='G9_AON5';G='GND'
def pins(n):
 xml=W/(n+'.xml');subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(xml),str(H/n/'tidyboard.kicad_sch')],check=True);return {(node.get('ref'),node.get('pin')):e.get('name').replace('/','{slash}') if e.get('name').startswith('unconnected-(') else e.get('name') for e in ET.parse(xml).findall('./nets/net') for node in e}
x=pins('pragmatic-fit');x['U500','4']='CORE5_SRC';
for p in '589':x['U635',p]='HOST5_SRC'
for j,raw,load,a0 in [(970,'CORE5_SRC','+5V',G),(971,'HOST5_SRC','HOST5_REG',V)]:
 u,r,c=[s+str(j) for s in 'URC'];kp,kn=[s+str(j) for s in ['KPLUS','KMINUS']];d={r:[raw,kp,kn,load],u:[G,a0,'unconnected-('+u+'-ALERT-Pad3)','SAF_SDA','SAF_SCL',V,G,load,kn,kp],c:[V,G]}
 for ref,val in d.items():
  for i,v in enumerate(val,1):assert (ref,str(i)) not in x;x[ref,str(i)]=v
b=k.LoadBoard(str(B));native={(f.GetReference(),p.GetNumber()):p.GetNetname() for f in b.GetFootprints() for p in f.Pads() if p.GetNumber()};
for got in [pins(mod),native]:assert got==x,[(p,got.get(p),x.get(p)) for p in got.keys()|x.keys() if got.get(p)!=x.get(p)][:30]
with (W/'pins.csv').open('w') as f:
 w=csv.writer(f);w.writerow(('assembled_ref','pad','assembled_pcb_net'));w.writerows([*p,n] for p,n in sorted(x.items()))
print(hashlib.sha256(B.read_bytes()).hexdigest(),len(x),'named pins; original XML + two series cuts + dual monitor contract = new XML = board')
