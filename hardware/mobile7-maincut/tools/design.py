"""Placement in region-local millimetres. Source pin numbers, not logical pin order."""
from pathlib import Path
from dataclasses import dataclass
import uuid
root=Path(__file__).resolve().parents[1]
def uid(s): return str(uuid.uuid5(uuid.NAMESPACE_URL,'tidyboard/mobile7-maincut/'+s))
@dataclass
class Part:
    ref:str; value:str; fp:str; xy:tuple; pins:list; rot:float; mpn:str
parts={}
def part(ref,value,fp,xy,pins,mpn=None,rot=0):
    parts[ref]=Part(ref,value,fp,xy,[(str(i),*v) for i,v in enumerate(pins,1)],rot,mpn or value)
I='input';O='output';P='passive';D='open_collector';G='GND';A='G9_AON5';REF='REF4096';CL='G9_CLEAR';EN='G9_EN12'; MOT='MOTOR_MON'; W='PARK_N'; S='Package_TO_SOT_SMD:SOT-23'; SO='Package_SO:'
for ref,xy,a,b,n in [('U940',(10,5.8),'RUN_IN','RUN_OUT','PACK_I'),('U941',(30,5.8),'FIVE_IN','FIVE_OUT','FIVE_I')]:
    k=ref+'_K';part(ref,'INA253A3IPWR',SO+'TSSOP-20_4.4x6.5mm_P0.65mm',xy,[('IS-',b,P)]*3+[('SH-',k+'N',P),('IN-',k+'N',I),('GND',G,P),('DNC',None,P),('NC',None,P),('VS',A,P),('REF2',G,I),('REF1',G,I),('NC',None,P),('OUT',n,O),('DNC',None,P),('RSVD',G,P),('IN+',k+'P',I),('SH+',k+'P',P)]+[('IS+',a,P)]*3)
part('U942','ATtiny84A-SSUR',SO+'SOIC-14_3.9x8.7mm_P1.27mm',(20,15.5),[('VCC',A,P),('PB0/XTAL1','XT1',P),('PB1/XTAL2','XT2',P),('PB3/RST','ISP_RST',P),('PB2','PARK_SINK',P),('PA7','G9_CORE_ON',I),('PA6/MOSI','ISP_MOSI',P),('PA5/MISO','MAIN_BLOCK',P),('PA4/SCK','MOT_BLOCK',P),('PA3/ADC3',MOT,I),('PA2/ADC2','FIVE_I',I),('PA1/ADC1','PACK_I',I),('PA0/AREF',REF,I),('GND',G,P)])
part('U943','REF3440IDBVR',S+'-6',(20,5.7),[('GND_F',G,P),('GND_S',G,P),('EN',A,I),('IN',A,P),('OUT_S',REF,I),('OUT_F',REF,O)])
part('U944','TLV1704AIPWR',SO+'TSSOP-14_4.4x5mm_P0.65mm',(8,14.5),[('OUT2','OC_TIME',D),('OUT1',CL,D),('V+',A,P),('1-','PACK_I',I),('1+','HARD_REF',I),('2-','SLOW_REF',I),('2+','PACK_I',I),('3-','T_CAP',I),('3+','HALF_REF',I),('4-','PACK_I',I),('4+','WARN_REF',I),('V-',G,P),('OUT4',W,D),('OUT3',CL,D)])
part('Y940','CSTCR8M00G53-R0','Crystal:Resonator_SMD_Murata_CSTCR_4.5x2x1.15mm',(14.6,13.6),[('IN','XT1',P),('GROUND',G,P),('OUT','XT2',P)])
for i,n,d,xy in [(940,'MOT_BLOCK',EN,(29,14)),(941,'MAIN_BLOCK',CL,(8.3,21)),(942,'PARK_SINK',W,(29,20))]:part('Q'+str(i),'2N7002-7-F',S,xy,[('G',n,I),('S',G,P),('D',d,P)])
part('Q943','MMBT3906-7-F',S,(34.5,14.2),[('B','MODE_BASE',P),('E','HOST_3V3',P),('C','MOBILE_OK',P)])
def r(i,val,a,b,xy,mpn,rot=0):part('R'+str(i),val,'Resistor_SMD:R_0603_1608Metric',xy,[('1',a,P),('2',b,P)],mpn,rot)
def cap(i,val,a,b,xy,mpn):part('C'+str(i),val,'Capacitor_SMD:C_0603_1608Metric',xy,[('1',a,P),('2',b,P)],mpn)
for i,n,xy in [(940,'MOT_BLOCK',(31,12)),(941,'MAIN_BLOCK',(8,18)),(942,'PARK_SINK',(32,17)),(943,'ISP_RST',(14.1,18)),(944,'PACK_I',(11,11)),(945,'FIVE_I',(27.2,11)),(946,MOT,(24.6,14))]:r(i,'47k',G if n==MOT else A,n,xy,'RC0603FR-0747KL')
r(947,'21.5k 0.1%',REF,'HARD_REF',(4.2,12.2),'RT0603BRD0721K5L');r(948,'100k 0.1%','HARD_REF',G,(4.2,15),'RT0603BRD07100KL')
for i,v,ab,xy,mpn in [(940,'100n',A,(10,9.8),'GRM188R71H104KA93D'),(941,'100n',A,(30.5,9.8),'GRM188R71H104KA93D'),(942,'100n',A,(19.5,10.15),'GRM188R71H104KA93D'),(943,'1u',REF,(23.2,7.6),'GRM188R71C105KA12D'),(944,'100n',A,(5,17.8),'GRM188R71H104KA93D'),(945,'1u',A,(16.4,7.5),'GRM188R71C105KA12D')]:cap(i,v,ab,G,xy,mpn)
for i,(a,b,xy,val,mpn) in enumerate([ (REF,'SLOW_REF',(3,8),'42.2k','RT0603BRD0742K2L'),('SLOW_REF',G,(3,10),'100k','RT0603BRD07100KL'),(REF,'WARN_REF',(5.5,8),'49.9k','RT0603BRD0749K9L'),('WARN_REF',G,(5.5,10),'100k','RT0603BRD07100KL'),(REF,'HALF_REF',(12,18),'100k','RT0603BRD07100KL'),('HALF_REF',G,(12,20),'100k','RT0603BRD07100KL'),(REF,'T_CAP',(33,21),'1M','RC0603FR-071ML'),('T_CAP','OC_TIME',(35,19),'1k','RC0603FR-071KL') ],949):r(i,val,a,b,xy,mpn)
r(959,'10k','HOST_3V3',W,(36,19),'RC0603FR-0710KL');r(939,'1M',W,'WARN_REF',(4,10.8),'RC0603FR-071ML')
r(957,'22k','MODE_BASE','ISP_MOSI',(35.5,15.5),'RC0603FR-0722KL');r(958,'47k','HOST_3V3','MODE_BASE',(35.5,17),'RC0603FR-0747KL')
cap(946,'2.2u','T_CAP',G,(35,21),'GRM188R71C225KE15D')
for i,(net,xy) in enumerate([('RUN_IN',(17,3.75)),('RUN_OUT',(3,3.75)),('FIVE_IN',(37,3.75)),('FIVE_OUT',(23,3.75)),(A,(2.1,19)),(G,(2.1,21.6)),(CL,(5,21.8)),(EN,(37.8,14)),(W,(37.8,20)),(MOT,(37.8,11)),('G9_CORE_ON',(13,21.8)),('ISP_RST',(16,21.8)),('ISP_MOSI',(18.5,21.8)),('MAIN_BLOCK',(21,21.8)),('MOT_BLOCK',(23.5,21.8)),('HOST_3V3',(37.8,8)),('MOBILE_OK',(37.8,16.8))]):part('TP'+str(940+i),net,'TestPoint:TestPoint_Pad_D'+('3.0' if i<4 else '1.0')+'mm',xy,[('JOIN',net,P)],'BARE LAND')
