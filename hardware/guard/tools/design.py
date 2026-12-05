"""Authoritative pin and placement contract; all internal nets namespace-isolated."""
from dataclasses import dataclass
from pathlib import Path
import uuid
root=Path(__file__).resolve().parents[1]
def uid(s): return str(uuid.uuid5(uuid.NAMESPACE_URL,'tidyboard/guard/'+s))
@dataclass
class Part:
    ref:str; value:str; fp:str; pins:list; xy:tuple; rot:float=0
parts={}
G='GND'; PACK='+PACK_PROTECTED';RUN='PACK_RUN'; VIN='+12V_SERVO';OUT='SERVO_12V_SW';WARN='POWER_LOW_N';EN='SERVO_ENABLE';HOST='HOST_3V3'
external={G,PACK,RUN,VIN,OUT,WARN,EN,HOST}
def net(x):return x if not x or x in external else 'G9_'+x
def add(ref,v,fp,xy,pins,rot=0):
    parts[ref]=Part(ref,v,fp,[(str(i),name,net(n),typ) for i,(name,n,typ) in enumerate(pins,1)],xy,rot)
def pair(r,v,fp,xy,a,b,rot=0,names=('1','2')):add(r,v,fp,xy,[(names[0],a,'passive'),(names[1],b,'passive')],rot)
for i,(n,pos) in enumerate([(PACK,(2.8,7.28)),(G,(3,29)),(RUN,(20,5)),(VIN,(36,6)),(OUT,(45.7,6)),(WARN,(51,28)),(EN,(51,24)),(HOST,(51,32))]):
    fp='TestPoint:TestPoint_Pad_D'+('3.0' if i<5 else '2.0')+'mm'; add('TP'+str(900+i),n,fp,pos,[('JOIN',n,'power_out' if n in [G,PACK,VIN,HOST] else 'passive')])
sot='Package_TO_SOT_SMD:SOT-23'; tssop='Package_SO:TSSOP-14_4.4x5mm_P0.65mm'
P='power_in';O='power_out';I='input';D='open_collector';Q='output';N='passive'
add('U900','UA78M05CDCYR','Package_TO_SOT_SMD:SOT-223-3_TabPin2',(8,16),[('VIN',PACK,P),('COM',G,P),('5V','AON5',O)])
add('U901','LM4040AIM3-2.5/NOPB',sot,(18,19),[('K','REF',N),('A',G,N),('SUB',G,N)])
add('U902','TLV1704AIPWR',tssop,(25,16),[('OUT2','WARN_OK',D),('OUT1','CLEAR',D),('V+','AON5',P),('1−','REF',I),('1+','HARD_IN',I),('2−','REF',I),('2+','WARN_IN',I),('3−','DELAY',I),('3+','REF',I),('4−',G,I),('4+','REF',I),('V−',G,P),('OUT4',None,D),('OUT3','CLEAR',D)])
add('U903','SN74HC74PWR',tssop,(35,20),[('1CLR#','CLEAR',I),('1D','WARN_OK',I),('1CLK','ARM',I),('1PRE#','AON5',I),('1Q','CORE_ON',Q),('1Q#','CORE_OFF',Q),('GND',G,P),('2Q#','SHED',Q),('2Q','ALLOW',Q),('2PRE#','AON5',I),('2CLK','ARM',I),('2D','AON5',I),('2CLR#','WARN_OK',I),('VCC','AON5',P)])
# Q# is sufficient for B, do not fan out an unused pin.
p=parts['U903'];p.pins[8]=(p.pins[8][0],p.pins[8][1],None,Q)
add('U904','TLV803EA43DBZR',sot,(27,27),[('GND',G,P),('RESET#','CLEAR',D),('VDD','AON5',P)])
add('U905','TPS259474LRPWR','GuardParts:RPW0010A',(40,6),[('EN/UVLO','EN12',I),('OVLO','OV12',I),('PG',None,D),('PGTH',G,I),('IN',VIN,P),('OUT',OUT,O),('DVDT','SLEW',N),('GND',G,P),('ILM','ILM',N),('ITIMER','OCT',N)])
add('Q900','DMP3007LK3-13','Package_TO_SOT_SMD:TO-252-2',(11.7,5),[('G','GATE',I),('D',RUN,N),('S',PACK,N)])
for i,g,d,pos in [(901,'CORE_ON','PULL',(14,10)),(902,'SHED',WARN,(45,28)),(903,'SHED','EN12',(43,16)),(904,'CORE_OFF','EN12',(47,16))]:
    add('Q'+str(i),'2N7002-7-F',sot,pos,[('G',g,I),('S',G,N),('D',d,N)])
rfps={'0603':'0603_1608','0805':'0805_2012','1206':'1206_3216','2512':'2512_6332'}
def r(i,value,xy,a,b,size='0603',rot=0):pair('R'+str(i),value,'Resistor_SMD:R_'+rfps[size]+'Metric',xy,a,b,rot)
r(900,'4.70k',(5,11),PACK,'GATE');r(901,'1.00k',(9,11),'GATE','PULL');r(902,'910R',(10,22),'AON5',G);r(903,'4.99k',(18,22),'AON5','REF')
r(904,'33.2k 0.1%',(17,14),PACK,'HARD_IN');r(905,'10.0k 0.1%',(18,16.5),'HARD_IN',G);r(906,'332k 0.1%',(21,13),'HARD_IN','CLEAR');r(907,'37.4k 0.1%',(19,10),PACK,'WARN_IN');r(908,'10.0k 0.1%',(23,9),'WARN_IN',G);r(909,'332k 0.1%',(27,10),'WARN_IN','WARN_OK')
r(910,'4.70k',(30,13),'AON5','CLEAR');r(911,'4.70k',(31,15),'AON5','WARN_OK');r(912,'330k 1%',(28,21),'SHED','DELAY');r(913,'1.00k',(30,25),'DISCH','CORE_ON');r(914,'10.0k',(35,28),'ARM',G)
r(915,'10.0k',(48,30),HOST,WARN);r(916,'4.70k',(49,20),EN,'EN12');r(917,'22.0k',(44,20),'EN12',G);r(918,'1.30k 0.1%',(42.5,3.6),'ILM',G);r(919,'100k 0.1%',(35,9),VIN,'OV12');r(920,'10.0k 0.1%',(36,11),'OV12',G);r(921,'330R 1W',(47,9.6),OUT,G,'2512');r(922,'100k',(15,13),'CORE_ON',G)
cfps={'0603':'0603_1608','0805':'0805_2012','1206':'1206_3216','1210':'1210_3225'}
def c(i,value,xy,a,b,size='0603',rot=0):pair('C'+str(i),value,'Capacitor_SMD:C_'+cfps[size]+'Metric',xy,a,b,rot)
c(900,'470n 50V',(5,3),'GATE',PACK,'0805');c(901,'1u 50V',(3.3,18),PACK,G,'0805');c(902,'1u 25V',(9,20),'AON5',G,'0805');c(903,'100n 25V',(22,19),'AON5',G);c(904,'100n 25V',(35,16.5),'AON5',G);c(905,'47u 25V X7R',(24,23),'DELAY',G,'1210');c(906,'100n 25V',(25,30),'AON5',G);c(907,'3.3n C0G',(39,9.5),'SLEW',G);c(908,'3.3u 25V X7R',(42,1.8),'OCT',G,'1206');c(909,'1u 50V',(36.2,1.8),VIN,G,'0805');c(910,'1u 50V',(44,6),OUT,G,'0805');
pair('C911','1000u 25V LOW ESR','Capacitor_THT:CP_Radial_D10.0mm_P5.00mm',(51,6),OUT,G,names=('+','−'))
pair('D900','1N4148W-7-F','Diode_SMD:D_SOD-123',(30,29),'DISCH','DELAY',names=('K','A'))
pair('SW900','ARM / B3F-1000','Button_Switch_THT:SW_TH_Tactile_Omron_B3F-100x',(35,29),'AON5','ARM')
# high-frequency input flyback and output Schottky clamp per SLVSFC9C §10
pair('D901','SMAJ13A','Diode_SMD:D_SMA',(31,5),VIN,G,names=('K','A'))
pair('D902','SS34','Diode_SMD:D_SMC',(54,14),OUT,G,names=('K','A'))
