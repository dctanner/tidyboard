"""Create placed board, hand-laid power trunks, then optionally apply an external SES.
Run from project root with KiCad 10 bindings. Use /tmp for interchange files. This
regenerates placement; use the checked-in routed .kicad_pcb as the working design.
"""
import os,sys,subprocess,tempfile,re,xml.etree.ElementTree as ET
from pathlib import Path
from uuid import UUID,uuid5
import pcbnew as p
from circuit import parts
os.chdir(Path(__file__).resolve().parents[1]);tmp=Path(os.getenv('BATTERY_WORK','/tmp/battery-routing'));tmp.mkdir(parents=True,exist_ok=True)
basename='battery.kicad_pcb'
def uid(s):return str(uuid5(UUID('feb14ec8-98bf-4350-9eff-37f881235817'),s))
mm=p.FromMM
def v(x,y):return p.VECTOR2I(mm(x+35),mm(y+35))
def xy(pt):return (round(p.ToMM(pt.x)-35,5),round(p.ToMM(pt.y)-35,5))
def fill(b):b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());b.BuildConnectivity()
if len(sys.argv)>1 and sys.argv[1]=='import':
    b=p.LoadBoard(basename);assert p.ImportSpecctraSES(b,str(tmp/'power.ses'))
    # Extensive uninterrupted return copper on In1 and bottom, but NEVER joined to RAW_NEG.
    for layer in (p.In1_Cu,p.B_Cu,p.F_Cu):
        z=p.ZONE(b);z.SetLayer(layer);z.SetNetCode(b.FindNet('GND').GetNetCode());z.SetLocalClearance(mm(.28));z.SetMinThickness(mm(.22));z.SetPadConnection(p.ZONE_CONNECTION_FULL)
        o=z.Outline();o.NewOutline();
        for x,y in [(0,0),(106,0),(106,78),(0,78)]:pt=v(x,y);o.Append(pt.x,pt.y)
        b.Add(z)
    fill(b);p.SaveBoard(basename,b);sys.exit(0)
b=p.BOARD(); b.SetCopperLayerCount(4);b.SetFileName(str(Path(basename).resolve()));
xml=tmp/'circuit.xml';subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(xml),'battery.kicad_sch'],check=True)
net={};padinfo={};fps={}
for e in ET.parse(xml).findall('.//nets/net'):
    n=e.get('name');nn=p.NETINFO_ITEM(b,n);b.Add(nn);net[n]=nn
    for node in e:padinfo[node.get('ref'),node.get('pin')]=(nn,node.get('pinfunction',''),node.get('pintype','passive'))
libroot=Path(os.environ['KICAD10_FOOTPRINT_DIR'])
for ref,obj in parts.items():
    lib,name=obj.fp.split(':');f=p.FootprintLoad(str(libroot/(lib+'.pretty')),name); assert f,(ref,name)
    f.SetFPIDAsString(obj.fp);f.SetReference(ref);f.SetValue(obj.value);f.SetPath(p.KIID_PATH('/'+uid(ref)));f.SetSheetfile('battery.kicad_sch');f.SetSheetname('');x,y,rot=obj.pos;f.SetPosition(v(x,y));f.SetOrientationDegrees(rot);f.Reference().SetTextSize(p.VECTOR2I(mm(.8),mm(.8)));f.Reference().SetTextThickness(mm(.13));f.Reference().SetVisible(False);b.Add(f);fps[ref]=f
    for pad in f.Pads():
        num=pad.GetNumber();
        if not num:continue
        n,fn,typ=padinfo[ref,num];pad.SetNet(n);pad.SetPinFunction(fn);pad.SetPinType(typ)
for i,(x,y) in enumerate([(4,4),(102,4),(4,74),(102,74)]):
    lib='MountingHole';name='MountingHole_3.2mm_M3';f=p.FootprintLoad(str(libroot/(lib+'.pretty')),name);f.SetFPIDAsString(f'{lib}:{name}');f.SetReference(f'H{i+1}');f.SetValue('M3 NPTH');f.SetAttributes(p.FP_BOARD_ONLY|p.FP_EXCLUDE_FROM_BOM|p.FP_EXCLUDE_FROM_POS_FILES);f.Reference().SetVisible(False);f.SetPosition(v(x,y));b.Add(f)
for a,c in zip([(0,0),(106,0),(106,78),(0,78)],[(106,0),(106,78),(0,78),(0,0)]):
    line=p.PCB_SHAPE(b);line.SetShape(p.SHAPE_T_SEGMENT);line.SetStart(v(*a));line.SetEnd(v(*c));line.SetWidth(mm(.05));line.SetLayer(p.Edge_Cuts);b.Add(line)
def legend(s,x,y,size=1,layer=p.F_SilkS):
    t=p.PCB_TEXT(b);t.SetText(s);t.SetPosition(v(x,y));t.SetLayer(layer);t.SetTextSize(p.VECTOR2I(mm(size),mm(size)));t.SetTextThickness(mm(max(.13,size*.15)));b.Add(t)
for s,x,y,z in [('TIDYBOARD   /   3S BATTERY',59,4,1.4),('ENG A   •   NOT FOR BATTERY TEST',59,7,1),('J201  RAW PACK',30,28,.95),('F201  15A',39,25,1),('J301   LOAD ONLY',86,22,1),('K301   RUN  /  CHG',60,12,1),('J202   TAPS',8,67,1),('J203   2x 103AT',32,76,1),('J101   15V DC ONLY',55,76,1),('1:0V',5,49,.85),('1:CHG TS',25,65,.85),('1:+',50,72,.85),('1:+',92,14,.85),('U101',81,65.5,.9),('U201',22,59.8,.9),('2 A CC / 12.60 V CV',88,72,1)]:legend(s,x,y,z)
# Remaining assembly references are on F.Fab. Use small, non-overlapping field positions in the final assembly silk where space permits.
def pad(ref,num):return fps[ref].FindPadByNumber(str(num))
def route(n,seq,w,layer=p.F_Cu):
    for a,c in zip(seq,seq[1:]):
        if a==c:continue
        t=p.PCB_TRACK(b);t.SetStart(v(*a));t.SetEnd(v(*c));t.SetWidth(mm(w));t.SetLayer(layer);t.SetNet(net[n]);t.SetLocked(True);b.Add(t)
def end(ref,num):return xy(pad(ref,num).GetPosition())
def join(n,r1,n1,mid,r2,n2,w,layer=p.F_Cu):route(n,[end(r1,n1),*mid,end(r2,n2)],w,layer)
join('/RAW_NEG','J201',1,[(19,18)],'R201',1,2.6)
join('/SHUNT_LOW','R201',2,[],'Q201',3,2.6)
join('/FET_D','Q201',2,[],'Q202',2,2.1,p.B_Cu)
route('GND',[end('Q202',3),(22,42)],2.1,p.B_Cu)
route('GND',[(22,42),(31,42),(50,23),(50,17),(56,11),(78.92,11),end('J301',2)],3,p.B_Cu)
join('/RAW_POS','J201',2,[],'F201',1,3.0)
route('/RAW_POS',[(36,17),(36,20.4)],2.8)
route('/FUSED_POS',[(45.92,17),(45.92,20.4),(49.52,24),(59.5,24),(67,24)],2.8)
route('/RUN',[(59.5,29),(67,29),(72.92,29)],2.8)
route('/RUN',[(72.92,29),end('Q301',3)],2.4)
route('/CHARGE_BAT',[(59.5,19),(67,19)],1.2)
route('+PACK_PROTECTED',[end('Q301',2),(76.46,27.54)],2.1,p.B_Cu)
route('+PACK_PROTECTED',[(76.46,27.54),(76.46,24.54),end('J301',1)],2.8,p.B_Cu)
# Charge power stage: lock local switch-node and inductor-to-shunt links before routing remaining signals.
route('/SW',[end('U101',1),end('U101',24),(81.75,50.95),(82.275,50.425),end('L101',1)],.48)
join('/L_SENSE','L101',2,[],'R116',1,1.0)
# Add the local HF loop links first. Farther shunt/bias branches must not split them.
route('/PVCC',[end('U101',2),end('U101',3)],.27)
route('GND',[end('U101',22),end('U101',23)],.27)
# Battery charger high-current paths. Signal routing must not be the power path.
join('/ADAPTER','J101',1,[(54,68),(50.54,64.54)],'Q101',2,1.1)
join('/AC_SOURCE','Q101',3,[(53.08,62.84)],'Q102',3,1.1,p.B_Cu)
join('/ACP','Q102',2,[(61.46,54.5),(66.46,49.5)],'R105',1,1.1)
join('/PVCC','R105',2,[(74.225,49.5)],'C107',1,1.1)
join('/PVCC','C107',1,[(77.5,52.775),(78.5,52.775)],'U101',2,.48)
join('/PVCC','C108',1,[(78.45,51.525),(77.9,51.525)],'C107',1,.48)
route('GND',[end('U101',22),(81.9,53.25),(81.5,53.65)],.2)
join('/CHARGE_BAT','R116',2,[(96.425,47.8)],'C115',1,1.05)
join('/CHARGE_BAT','C115',1,[],'C116',1,1.05)
route('/CHARGE_BAT',[end('R116',2),(93.2625,32.7625),(76.5,16),(70,16),(67,19)],1.05)
# Stitch the ceramic capacitor returns at the pads to In1, and to bottom ground pour.
for ref,dx,dy in [('C107',-1.2,0),('C107',1.2,0),('C108',0,-.7),('C115',0,-1),('C116',0,-1),('C110',0,.7)]:
    x,y=end(ref,2); pos=(x+dx,y+dy);route('GND',[(x,y),pos],.36); via=p.PCB_VIA(b);via.SetPosition(v(*pos));via.SetWidth(mm(.7));via.SetDrill(mm(.35));via.SetNet(net['GND']);via.SetLocked(True);b.Add(via)
# Separate Kelvin traces originate on the inner edges of the actual shunt lands.
for a,b1,c,d in [('R105',1,'R117',1),('R105',2,'R118',1),('R116',1,'R119',1),('R116',2,'R120',1),('R201',1,'R215',1),('R201',2,'R216',1)]:
    join(pad(a,b1).GetNetname(),a,b1,[],c,d,.25)
# Fan all eight left-side analog/control pins as a bank. A common straight lead
# before the fan makes the 0.5 mm pitch package escape manufacturable without microvias.
for pn in range(4,12):
    nn=pad('U101',pn).GetNetname();x,y=end('U101',pn);yy=round(53.75+.70*(pn-4),3);xx=75.7 if pn%2==0 else 74.8;pos=(xx,yy)
    route(nn,[(x,y),(78.55,y),(76.65,yy),pos],.20)
    vi=p.PCB_VIA(b);vi.SetPosition(v(*pos));vi.SetWidth(mm(.60));vi.SetDrill(mm(.30));vi.SetNet(net[nn]);vi.SetLocked(True)
    if pn!=11:b.Add(vi)
    if pn in (4,11):route(nn,[pos,end('C106' if pn==4 else 'C112',1)],.23)
# Fine-pitch QFN escape for paired charge-current inputs: offset vias for solder/clearance.
for pn,nn,pos in [(16,'/IBAT_P',(85.4,56.45)),(15,'/IBAT_N',(84.15,57.25)),(17,'/ACSET',(85.9,55.45)),(18,'/OVPSET',(84.5,54.85))]:
    route(nn,[end('U101',pn),*{15:[(83.65,56.75)],16:[(83.65,56.25)],17:[(83.48,55.75),(85.1,55.65)],18:[(83.48,55.25)]}.get(pn,[]),pos],.2);vi=p.PCB_VIA(b);vi.SetPosition(v(*pos));vi.SetWidth(mm(.6));vi.SetDrill(mm(.30));vi.SetNet(net[nn]);vi.SetLocked(True);b.Add(vi)
# Consecutive identical VC inputs (3S configuration).
route('/VC3',[end('U201',3),end('U201',4),end('U201',5)],.27)
b.BuildConnectivity();p.SaveBoard(basename,b)
assert p.ExportSpecctraDSN(b,str(tmp/'power.dsn'))
# Keep the first internal copper layer for a nearly continuous protected ground plane.
dsn=tmp/'power.dsn';s=dsn.read_text().replace('(layer In1.Cu\n      (type signal)','(layer In1.Cu\n      (type power)');dsn.write_text(s)
