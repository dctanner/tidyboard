"""Full source-vs-artwork contract, frozen donor except explicit ECO. Produce independent CAM oracle from SCH XMLs and known circuit function, not track labels."""
from pathlib import Path
import csv,sys,subprocess,xml.etree.ElementTree as E,hashlib
import pcbnew as k
W=Path(sys.argv[1]);H=Path(__file__).resolve().parents[2]/'hardware';B=H/'pragmatic-fit/tidyboard.kicad_pcb';V='G9_AON5';G='GND'
def pins(name):
 s=H/name/'tidyboard.kicad_sch';x=W/(name+'.xml');subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(x),str(s)],check=True);return {(node.get('ref'),node.get('pin')):n.get('name').replace('/','{slash}') if n.get('name').startswith('unconnected-(') else n.get('name') for n in E.parse(x).findall('./nets/net') for node in n}
expected=pins('size25-six');del expected['TP902','1'],expected['TP510','1'];expected['J800','2']='MC_CABLE';expected['Q900','2']='PC_DRAIN';expected['R916','1']='MC_ARMED'
parts={'U930':[V,'unconnected-(U930-OUT-Pad2)','MC_LIMIT',G,G,'MC_CLEAR_N','MC_KN','MC_KP'],'R930':['SERVO_12V_SW','MC_KP','MC_KN','MC_CABLE'],'R931':['MC_LIMIT',G],'R932':[V,'MC_CLEAR_N'],'R933':['GPIO22',G],'D930':['G9_CLEAR','MC_CLEAR_N'],'D931':['G9_WARN_OK','MC_CLEAR_N'],'U931':['G9_ARM','G9_CORE_ON','unconnected-(U931-QB-Pad3)',G,'MC_ARMED','MC_CLEAR_N',V,V],'U932':['GPIO22',G,G,'MC_CLEAR_N',V],'U934':[V,'PC_CURRENT','PC_LIMIT',G,G,'PC_ALERT_N','PC_KN','PC_KP'],'R934':['PC_DRAIN','PC_KP','PC_KN','+PACK_RUN'],'R935':['PC_LIMIT',G],'D934':['PC_ALERT_N','MC_CLEAR_N'],'R936':['G9_REF','PC_THRESH'],'R937':['PC_THRESH',G],'R938':['PC_THRESH','PC_ALERT_N'],'R939':[V,'PC_ALERT_N'],'C935':['PC_THRESH',G],'U935':['PC_THRESH',G,'PC_CURRENT','G9_CLEAR',V]};parts.update({r:[V,G] for r in ('C930','C931','C932','C934','C936')});assert len(parts)==24
host='HOST5_REG';move='C532 R530 C531 TP553 C603 U530 U12 C51 R601 R603 R602 R48 U22 C602'.split();expected={key:host if n=='+5V' and key[0] in move else n for key,n in expected.items()}
parts.update({'U635':['BUCK_VIN','unconnected-(U635-SW-Pad2)','unconnected-(U635-CBOOT-Pad3)','unconnected-(U635-RBOOT-Pad4)',host,G,'unconnected-(U635-VCC-Pad7)',host,host,'HOST_FB',G,'HOST_RT','unconnected-(U635-PG-Pad13)','BUCK_VIN','unconnected-(U635-NC-Pad15)','BUCK_VIN',G,G,G,G],'R635':[host,'HOST_FB'],'R636':['HOST_FB',G],'R637':['HOST_RT',G],'C641':['HOST_FB',host]});parts.update({r:['BUCK_VIN',G] for r in ('C635','C636')});parts.update({r:[host,G] for r in ('C637','C638','C639','C640')});assert len(parts)==35
for r,ns in parts.items():
 for i,n in enumerate(ns,1):assert (r,str(i)) not in expected;expected[r,str(i)]=n
b=k.LoadBoard(str(B));native={(f.GetReference(),p.GetNumber()):p.GetNetname() for f in b.GetFootprints() for p in f.Pads() if p.GetNumber()};x=pins('pragmatic-fit');
for got in (x,native):assert got==expected,[(p,got.get(p),expected.get(p)) for p in got.keys()|expected.keys() if got.get(p)!=expected.get(p)][:20]
with (W/'pins.csv').open('w') as f:
 w=csv.writer(f);w.writerow(('assembled_ref','pad','assembled_pcb_net'));w.writerows([*p,n] for p,n in sorted(expected.items()))
print(hashlib.sha256(B.read_bytes()).hexdigest(),len(expected),'named pins; original XML + explicit cut contract = new XML = board')
