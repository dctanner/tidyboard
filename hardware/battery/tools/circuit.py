"""Authoritative battery interface, connectivity, and placement in mm. See README."""
from dataclasses import dataclass
@dataclass
class Part:
    ref:str; kind:str; value:str; fp:str; pins:dict; pos:tuple; group:int
parts={}; defs={}
def define(k,pins): defs[k]=[(str(n),name,typ) for n,name,typ in pins]
def row(k,names,types): define(k,[(i+1,name,types.get(i+1,'input')) for i,name in enumerate(names.split())])
def add(ref,k,val,fp,nets,x,y,rot=0,g=None):
    ns=nets.split(); pp=defs[k]; assert len(ns)==len(pp),(ref,ns,pp)
    parts[ref]=Part(ref,k,val,fp,dict(zip([p[0] for p in pp],ns)),(x,y,rot),g or int(''.join(i for i in ref if i.isdigit())[0]))
for k in ('R','C','L','Fuse','TVS'):
    define(k,[(1,'~','passive'),(2,'~','passive')]);
define('Diode',[(1,'K','passive'),(2,'A','passive')]);define('LED',defs['Diode']);define('NMOS',[(1,'G','input'),(2,'D','passive'),(3,'S','passive')]);define('Relay',[(n,k,'passive') for n,k in [('A1','COIL+'),('A2','COIL−'),('11','COM'),('12','NC: RUN'),('14','NO: CHARGE')]])
for k,names in [('XT60','B− B+'),('Tap','B0 B1 B2 B3'),('NTCs','CHG_TS CHG_RTN BMS_TS BMS_RTN'),('Adapter','+15V RTN'),('Output','PROTECTED+ RTN')]:
    row(k,names,{i:'passive' for i in range(1,5)})
row('BQ24133','SW PVCC PVCC AVCC ACN ACP CMSRC ACDRV STAT TS TTC VREF ISET CELL SRN SRP ACSET OVPSET BATDRV REGN BTST PGND PGND SW AGND',{1:'output',2:'power_in',3:'power_in',4:'power_in',7:'output',8:'output',9:'open_collector',12:'power_out',19:'output',20:'power_out',21:'passive',22:'power_in',23:'power_in',24:'output',25:'power_in'})
# Parallel SW pins are the same semiconductor node; treating one as passive avoids alleging two drivers.
defs['BQ24133'][23]=('24','SW','passive')
row('BQ7791501','VDD AVDD VC5 VC4 VC3 VC2 VC1 VC0 VSS SRP SRN DSG CHG LD LPWR CBI OCDP TS VTB CCFG CBO PRES CTRC CTRD',{1:'power_in',2:'power_out',9:'power_in',12:'output',13:'output',15:'output',19:'output',21:'output'})
row('LM74700','VCAP GND EN CATHODE GATE ANODE',{1:'output',2:'power_in',5:'output'})
rf=lambda s:'Resistor_SMD:R_'+s+'Metric'; cf=lambda s:'Capacitor_SMD:C_'+s+'Metric'; n='0603_1608'; m='0805_2012'; big='2512_6332'; large='1210_3225'; p12='1206_3216'
def R(ref,val,ns,x,y,rot=0,sz=n):add('R'+str(ref),'R',val,rf(sz),ns,x,y,rot)
def C(ref,val,ns,x,y,rot=0,sz=n):add('C'+str(ref),'C',val,cf(sz),ns,x,y,rot)
def Q(ref,ns,x,y,rot=0):add('Q'+str(ref),'NMOS','CSD18535KCS','Package_TO_SOT_THT:TO-220-3_Vertical',ns,x,y,rot)
def D(ref,ns,x,y,rot=0):add('D'+str(ref),'Diode','SS14','Diode_SMD:D_SMA',ns,x,y,rot)
add('U101','BQ24133','BQ24133RGYR','Package_DFN_QFN:Texas_RGY_R-PVQFN-N24_EP2.05x3.1mm_ThermalVias','SW PVCC PVCC AVCC IAD_N IAD_P CMSRC ACDRV STAT TS_CHG TTC VREF ISET VREF IBAT_N IBAT_P ACSET OVPSET ! REGN BTST GND GND SW GND',81,55)
add('J101','Adapter','B2P-VH / 15 V DC','Connector_JST:JST_VH_B2P-VH_1x02_P3.96mm_Vertical','ADAPTER GND',54,70)
Q(101,'AC_GATE ADAPTER AC_SOURCE',48,64);Q(102,'AC_GATE ACP AC_SOURCE',64,57,180)
R(101,'2 Ω pulse','ADAPTER RC_DAMP',43,63,90,'2010_5025');C(101,'2.2 µF / 50 V','RC_DAMP GND',45.5,69,0,p12)
R(102,'4.02 k','ACDRV AC_GATE',69,57);R(103,'4.02 k','CMSRC AC_SOURCE',69,55)
R(104,'511 k','AC_GATE AC_SOURCE',57,54);C(102,'4.7 nF / 50 V','ADAPTER AC_GATE',53,55);C(103,'47 nF / 25 V','AC_GATE AC_SOURCE',57,52)
R(105,'20 mΩ / 1%','ACP PVCC',71.5,49.5,0,p12);C(104,'100 nF / 50 V','IAD_P IAD_N',73,42.5);C(105,'100 nF / 50 V','IAD_P GND',73,40.4)
R(117,'0 Ω Kelvin','ACP IAD_P',71,46.1,90);R(118,'0 Ω Kelvin','PVCC IAD_N',74.4,46.1,90)
D(101,'VBIAS ADAPTER',65,69); R(106,'10 Ω pulse','VBIAS AVCC',69,65,0,p12);C(106,'1 µF / 35 V','AVCC GND',72.65,53.75,180,m)
R(107,'1.00 M','ADAPTER OVPSET',96,59,90);R(108,'100 k','OVPSET GND',96,56,90)
C(107,'22 µF / 35 V','PVCC GND',76.4,50.2,90,large);C(108,'100 nF / 50 V','PVCC GND',79.5,49.7,90)
C(109,'47 nF / 25 V','SW BTST',84.6,52.7,-90);C(110,'1 µF / 16 V','REGN GND',87.3,53.8)
C(111,'1 µF / 16 V','VREF GND',79.1,60.5,90);C(112,'100 nF / 16 V','TTC GND',72.5,58.65,180)
R(109,'232 k','VREF ISET',82,60.5);R(110,'32.4 k','ISET GND',85,60.5);R(111,'100 k','VREF ACSET',88,59,90);R(112,'32.4 k','ACSET GND',91,59,90)
R(113,'6.81 k','VREF TS_CHG',76,63.5);R(114,'133 k','TS_CHG GND',79.5,63.5)
R(115,'1.50 k','VREF LED_A',73,62);add('D102','LED','GREEN / charge','LED_SMD:LED_0805_2012Metric','STAT LED_A',73,68)
add('L101','L','IHLP2020CZER3R3M01','Inductor_SMD:L_Vishay_IHLP-2020','SW L_SENSE',84.7,47.8)
R(116,'10 mΩ / 1%','L_SENSE CHARGE_BAT',91.8,47.8,0,p12);C(113,'100 nF / 25 V','IBAT_P IBAT_N',97,41)
R(119,'0 Ω Kelvin','L_SENSE IBAT_P',89.9,44.35,90);R(120,'0 Ω Kelvin','CHARGE_BAT IBAT_N',96,44.35,90)
C(114,'100 nF / 25 V','IBAT_P GND',99.5,43.2,90);C(115,'10 µF / 50 V','CHARGE_BAT GND',97,48.7,-90,large);C(116,'10 µF / 50 V','CHARGE_BAT GND',101,48.7,-90,large)
add('J201','XT60','AMASS XT60PW-M','Connector_AMASS:AMASS_XT60PW-M_1x02_P7.20mm_Horizontal','RAW_NEG RAW_POS',20,17)
add('J202','Tap','B4B-XH-A / cell taps','Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical','TAP0 TAP1 TAP2 TAP3',4,54,270)
add('J203','NTCs','B4B-PH-K / dual 103AT','Connector_JST:JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical','TS_CHG GND TS_BMS RAW_NEG',29,70)
add('U201','BQ7791501','BQ7791501PWR','Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm','BMS_VDD AVDD VC3 VC3 VC3 VC2 VC1 VC0 RAW_NEG BMS_SRP BMS_SRN DSG CHG LD ! RAW_NEG OCDP TS_BMS VTB RAW_NEG ! PRES RAW_NEG RAW_NEG',21,54)
add('F201','Fuse','15 A MINI 0297015','Fuse:Fuseholder_Blade_Mini_Keystone_3568','RAW_POS FUSED_POS',36,17)
R(201,'2 mΩ / 1% / 2 W','RAW_NEG SHUNT_LOW',19,24,-90,big)
R(215,'100 Ω','RAW_NEG BMS_SRP',22.5,21);R(216,'100 Ω','SHUNT_LOW BMS_SRN',22.5,27);C(207,'100 nF / 16 V','BMS_SRP BMS_SRN',17.8,60.4)
Q(201,'DSG_G FET_D SHUNT_LOW',13.92,34);Q(202,'CHG_G FET_D GND',13.92,42)
R(202,'4.53 k','DSG DSG_G',13,45,90);R(203,'1.00 M','DSG_G SHUNT_LOW',9,35,90)
R(204,'1.00 k','CHG CHG_G',13,49,90);R(205,'1.00 M','CHG_G GND',10,43,90)
R(206,'470 k','LD GND',27,50);R(207,'100 k','OCDP RAW_NEG',27,53);R(208,'10.0 k','VTB TS_BMS',29,55)
R(209,'10.0 k','FUSED_POS PRES',27,58.5);R(210,'1.00 k','FUSED_POS BMS_VDD',17,48,90)
C(201,'1 µF / 35 V','BMS_VDD RAW_NEG',19.2,48,90,m);C(202,'1 µF / 16 V','AVDD RAW_NEG',14.8,51,90)
for i in range(4):R(211+i,'33 Ω / 0.25 W',f'TAP{i} VC{i}',10,61-i*2.5,0,p12)
C(203,'1 µF / 16 V','VC3 VC2',14,54);C(204,'1 µF / 16 V','VC2 VC1',14,56);C(205,'1 µF / 16 V','VC1 RAW_NEG',14,58);C(206,'1 µF / 16 V','RAW_NEG VC0',14,60)
add('K301','Relay','G2RL-1-E DC12','Relay_THT:Relay_SPDT_Omron_G2RL-1-E','COIL GND FUSED_POS RUN CHARGE_BAT',67,44,180)
R(301,'82 Ω / 0.5 W','ADAPTER COIL',51,45,0,'2010_5025');add('D301','TVS','SMAJ15CA bidirectional','Diode_SMD:D_SMA','COIL GND',51,50)
Q(301,'ID_GATE +PACK_PROTECTED RUN',79,30,180)
add('U301','LM74700','LM74700QDBVRQ1','Package_TO_SOT_SMD:SOT-23-6','VCAP GND RUN +PACK_PROTECTED ID_GATE RUN',75,24)
C(301,'220 nF / 25 V','VCAP RUN',71.4,22.5);C(302,'100 nF / 25 V','RUN GND',77,20.5);C(303,'220 nF / 50 V','+PACK_PROTECTED GND',78.5,26.5)
add('J301','Output','MKDS 3/2-5,08 / LOAD','TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-3-2-5.08_1x02_P5.08mm_Horizontal','+PACK_PROTECTED GND',87,14,180)
