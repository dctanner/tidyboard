"""Design-contract checks independent of the generator, against exported native CAD.
Use --bom to refresh the assembly CSV (passives grouped only by exact value and land).
These are static checks, not battery qualification tests.
"""
import csv,math,re,subprocess,sys,tempfile,xml.etree.ElementTree as ET
from collections import defaultdict,Counter
from pathlib import Path
import pcbnew as pb
root=Path(__file__).resolve().parents[1]; pcb=root/'battery.kicad_pcb'; sch=root/'battery.kicad_sch'
with tempfile.TemporaryDirectory() as t:
    xml=Path(t)/'net.xml';subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(xml),str(sch)],check=True);x=ET.parse(xml)
components={c.get('ref'):(c.findtext('value'),c.findtext('footprint')) for c in x.findall('.//components/comp')}; pin={}; node=defaultdict(set)
for n in x.findall('.//nets/net'):
    name=n.get('name').removeprefix('/')
    for p in n.findall('node'):key=(p.get('ref'),p.get('pin'));pin[key]=name;node[name].add(key)
def pins(ref,ns):
    for num,name in ns.items():
        assert pin[ref,str(num)]==name,(ref,num,pin[ref,str(num)],name)
for ref,names in [('J201','RAW_NEG RAW_POS'),('J202','TAP0 TAP1 TAP2 TAP3'),('J203','TS_CHG GND TS_BMS RAW_NEG'),('J101','ADAPTER GND'),('J301','+PACK_PROTECTED GND'),('F201','RAW_POS FUSED_POS'),('Q201','DSG_G FET_D SHUNT_LOW'),('Q202','CHG_G FET_D GND'),('R201','RAW_NEG SHUNT_LOW'),('Q301','ID_GATE +PACK_PROTECTED RUN'),('Q101','AC_GATE ADAPTER AC_SOURCE'),('Q102','AC_GATE ACP AC_SOURCE'),('R117','ACP IAD_P'),('R118','PVCC IAD_N'),('R119','L_SENSE IBAT_P'),('R120','CHARGE_BAT IBAT_N')]:pins(ref,dict(enumerate(names.split(),1)))
pins('K301',{'11':'FUSED_POS','12':'RUN','14':'CHARGE_BAT','A1':'COIL','A2':'GND'});pins('U101',{5:'IAD_N',6:'IAD_P',10:'TS_CHG',11:'TTC',13:'ISET',14:'VREF',15:'IBAT_N',16:'IBAT_P',25:'GND'});pins('U201',{3:'VC3',4:'VC3',5:'VC3',6:'VC2',7:'VC1',8:'VC0',9:'RAW_NEG',10:'BMS_SRP',11:'BMS_SRN',16:'RAW_NEG',18:'TS_BMS',20:'RAW_NEG',23:'RAW_NEG',24:'RAW_NEG'});pins('U301',{1:'VCAP',2:'GND',3:'RUN',4:'+PACK_PROTECTED',5:'ID_GATE',6:'RUN'})
for i in range(4):
    rr='R'+str(211+i);pins(rr,{1:f'TAP{i}',2:f'VC{i}'});assert node[f'TAP{i}']=={('J202',str(i+1)),(rr,'1')}
assert node['RAW_POS']=={('J201','2'),('F201','1')} and node['FET_D']=={('Q201','2'),('Q202','2')};assert '7791501' in components['U201'][0];assert not any('USB' in field.upper() for pair in components.values() for field in pair)
def resistor(ref):
    s=components[ref][0];mag=float(re.match(r'[\d.]+',s)[0]);return mag*(1e3 if ' k' in s else 1e-3 if 'mΩ' in s else 1e6 if ' M' in s else 1)
def div(rtop,rbot):return resistor(rbot)/(resistor(rtop)+resistor(rbot))
cc=3.3*div('R109','R110')/(20*resistor('R116'));dpm=3.3*div('R111','R112')/(20*resistor('R105'));ocd=.035/resistor('R201');scd=.12/resistor('R201');assert 1.98<cc<2.05 and 1.98<dpm<2.05 and 13.8<ocd*.8/1.01<15 and scd==60
for ref in ['C115','C116']:assert components[ref][0]=='10 µF / 50 V'
f0=1/(2*math.pi*math.sqrt(3.3e-6*20e-6));assert 15000<f0<25000
board=pb.LoadBoard(str(pcb)); actual=Counter(t.GetClass() for t in board.GetTracks()); assert board.GetCopperLayerCount()==4 and actual['PCB_TRACK']>=400 and actual['PCB_VIA']>=50 and len(list(board.Zones()))==3
assert pcb.read_text().count('(thickness 0.07)')==2,'Expected 70 µm outer copper on both surfaces';assert len(list(board.GetFootprints()))==len(components)+4
print(f'KiCad {pb.Version()}: {len(components)} fitted design references, 4 board-only M3 holes; {actual["PCB_TRACK"]} trace segments, {actual["PCB_VIA"]} vias, 3 GND pours, 4 copper layers.')
print('Pin/net contract PASS: fused XT60, four individual RC tap inputs, isolated sensor returns, opposed FET topology, relay interlock, reverse-block output and dedicated charger port.')
print(f'Computed nominal CC={cc:.3f} A, DPM={dpm:.3f} A, LC resonance={f0/1000:.2f} kHz, OCD1={ocd:.1f} A, SCD={scd:.1f} A. No operational tests implied.')
if '--bom' in sys.argv:
    with (root/'checks/bom.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(('Reference','Value / part','KiCad footprint'));w.writerows((r,*components[r]) for r in sorted(components,key=lambda s:(re.sub(r'\d','',s),int(re.search(r'\d+',s)[0]))))
