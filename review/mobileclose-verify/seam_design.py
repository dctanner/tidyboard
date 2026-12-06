"""Engineering ECO on the joined carrier. All coords mm; do not program a target."""
from types import SimpleNamespace as NS
parts=[]
A='G9_AON5'; G='GND'; C='Capacitor_SMD:C_0603_1608Metric'; R='Resistor_SMD:R_0603_1608Metric'
def part(ref,value,mpn,fp,xy,names,nets,bottom=False,rot=0):
 assert len(names.split())==len(nets)
 parts.append(NS(ref=ref,value=value,mpn=mpn,fp=fp,xy=xy,bot=bottom,rot=rot,pins=[(str(i),name,n,'passive') for i,(name,n) in enumerate(zip(names.split(),nets),1)]))
# ATmega328P-AU pinout (Microchip DS40002061B Fig 1-1); ISP pogo pads use existing flat QFP lands.
part('U940','ATmega328P-AU','ATMEGA328P-AU','Package_QFP:TQFP-32_7x7mm_P0.8mm',(202.5,146),
 'PD3 PD4 GND VCC GND VCC PB6 PB7 PD5 PD6 PD7 PB0 PB1 PB2 PB3 PB4 PB5 AVCC ADC6 AREF GND ADC7 PC0 PC1 PC2 PC3 PC4 PC5 RESET PD0 PD1 PD2',
 ['G9_ARM','G9_CORE_ON',G,A,G,A,'SUP_X1','SUP_X2','SUP_MAIN_BLOCK','SUP_MOT_BLOCK','SUP_USB_N','MC_ARMED','SUP_HEART','SUP_SLOT_N','SUP_PARK_EXC','SUP_PARK_RET','SUP_ISP_SCK',A,None,'G9_REF',G,'SUP_VBAT_DIV','PC_CURRENT','MC_CURRENT','SUP_OUT_DIV','G9_OV12','SAF_SDA','SAF_SCL','SUP_RESET_N','G9_WARN_OK','MC_CLEAR_N','SUP_PG'])
part('J940','SUPPORT + REQUEST','BM06B-SRSS-TB(LF)(SN)','Connector_JST:JST_SH_BM06B-SRSS-TB_1x06-1MP_P1.00mm_Vertical',(202.8,163),'EXC RETURN USB_N HEART SLOT_N GND',['SUP_PARK_EXC','SUP_PARK_RET','SUP_USB_N','SUP_HEART','SUP_SLOT_N',G])
def res(i,val,mpn,xy,n1,n2,bot=False,rot=0):part('R'+str(i),val,mpn,R,xy,'1 2',[n1,n2],bot,rot)
def cap(i,xy,n1,bot=False):part('C'+str(i),'100n','GRM188R71E104KA01D',C,xy,'1 2',[n1,G],bot)
for i,(xy,n) in enumerate([((199.4,139.7),A),((205.7,152),A),((206,154),'G9_REF')]):cap(940+i,xy,n)
for i,(xy,n,out) in enumerate([((199.9,144.2),'SUP_MAIN_BLOCK','G9_CLEAR'),((204.3,144.2),'SUP_MOT_BLOCK','MC_CLEAR_N')]):
 part('Q'+str(940+i),'2N7002','2N7002P,215','Package_TO_SOT_SMD:SOT-23',xy,'G S D',[n,G,out],True)
 res(940+i,'47k','RC0603FR-0747KL',(xy[0],147.4),A,n,True)
res(942,'10k','RC0603FR-0710KL',(203.5,154),A,'SUP_PG',True)
res(943,'40.2k 0.1%','RT0603BRD0740K2L',(199.8,136.2),'+12V_SERVO','SUP_OV_DIV',True)
res(944,'10k 0.1%','RT0603BRD0710KL',(199.8,138.2),'SUP_OV_DIV',G,True)
part('U941','TLV1701AIDBVR','TLV1701AIDBVR','Package_TO_SOT_SMD:SOT-23-5',(204,138.5),'IN+ V- IN- OUT V+',['G9_REF',G,'SUP_OV_DIV','MC_CLEAR_N',A],True)
cap(943,(204,135.7),A,True)
res(945,'47k','RC0603FR-0747KL',(200,150),'SERVO_12V_SW','SUP_OUT_DIV',True)
res(946,'10k','RC0603FR-0710KL',(203.5,150),'SUP_OUT_DIV',G,True)
res(947,'10k','RC0603FR-0710KL',(199,154),A,'SUP_RESET_N',True)
res(948,'10k','RC0603FR-0710KL',(199,160),'SUP_PARK_RET',G,True)
res(951,'51.1k 0.1%','RT0603BRD0751K1L',(205.7,160.0),'+PACK_PROTECTED','SUP_VBAT_DIV',True)
res(952,'10k 0.1%','RT0603BRD0710KL',(202.5,160.0),'SUP_VBAT_DIV',G,True)
# The one pull-up pair for the private bus (5 V; 2.2k, qualify Cbus and VOL). Pad 1 is the integration landing.
res(949,'2.20k','RC0603FR-072K2L',(201,156.5),'SAF_SDA',A)
res(950,'2.20k','RC0603FR-072K2L',(204.5,156.5),'SAF_SCL',A)
part('TP944','SUP_ISP_SCK','','TestPoint:TestPoint_Pad_D1.0mm',(204,159),'1',['SUP_ISP_SCK'])
# ABM8 16 MHz 18 pF CL. PB3/PB4 only shared with unpowered-fixture ISP at the park connector.
part('Y940','16MHz 18pF','ABM8-16.000MHZ-B2-T','Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm',(198.9,153.2),'X1 CASE X2 CASE',['SUP_X1',G,'SUP_X2',G])
for i,(n,xy) in enumerate([('SUP_X1',(197.72,157.9)),('SUP_X2',(202.8,153.8))]):part('C'+str(944+i),'27p C0G','GRM1885C1H270JA01D',C,xy,'1 2',[n,G])
changes={'R918':('1.30k 0.1%','1.00k 0.1%','RT0603BRD071K3L','RT0603BRD071KL'),'R930':('10m 0.1% 35ppm/K','10m 0.1% 35ppm/K','WSK251210L00BEA','WSK2512R0100BEA'),'R931':('9.09k 0.1%','19.6k 0.1%','RT0603BRD079K09L','RT0603BRD0719K6L'),'R935':('20.5k 0.1%','25.5k 0.1%','RT0603BRD0720K5L','RT0603BRD0725K5L'),'R936':('30.1k 0.1%','20.0k 0.1%','RT0603BRD0730K1L','RT0603BRD0720KL'),'R937':('61.9k 0.1%','90.9k 0.1%','RT0603BRD0761K9L','RT0603BRD0790K9L')}
