"""Motor ECO cell. Coordinates local to carrier merge macro (mm). No experiment connectors."""
from pathlib import Path
import sys,os
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'outputs'))
from circuit import Part
P={}; BOM={}; G='GND'; V='HOST_3V3'; REF='MREF';F='MFAULT_N'; SLOT='MSLOT'; W='MPEAK'; IN='SERVO12_C911';OUT='MOTOR_CABLE';M='MOBILE_OK';A='GPIO22_ARM';Q='TO_R916';H='MHALF'; I='M_SIGNED';POR='MPOR_N'
def add(r,value,fp,names,nets,xy,mpn=None,rot=0):
 names=names.split();assert len(names)==len(nets),(r,names,nets)
 P[r]=Part(r,value,fp,[(str(i+1),p,n) for i,(p,n) in enumerate(zip(names,nets))],xy,rot);BOM[r]=mpn or value
SO='Package_SO:';SOT='Package_TO_SOT_SMD:';R='Resistor_SMD:R_0402_1005Metric'; C='Capacitor_SMD:C_0402_1005Metric'
def rr(n,v,a,b,x,y,code,prec=False):add('R'+str(n),v,R,'1 2',[a,b],(x,y),'RT0402BRD07'+code+'L' if prec else 'RC0402FR-07'+code+'L')
def cp(n,a,b,x,y):add('C'+str(n),'100nF',C,'1 2',[a,b],(x,y),'GRM155R71C104KA88D')
def tp(n,net,x,y,size=1):add('TP'+str(n),net,f'TestPoint:TestPoint_Pad_{size}.0x{size}.0mm','SPLICE',[net],(x,y),'PCB_ONLY')
add('R960','10m 0.1% 4-wire','Resistor_SMD:R_Shunt_Vishay_WSK2512_6332Metric_T1.19mm','I+ V+ V- I-',[IN,'MKP','MKN',OUT],(7,4),'WSK251210L00BEA')
add('U960','INA240A1PWR',SO+'TSSOP-8_4.4x3mm_P0.65mm','NC IN+ IN- GND VS REF2 REF1 OUT',[None,'MKP','MKN',G,V,G,REF,I],(7,10))
add('U961','TLV9024PWR',SO+'TSSOP-14_4.4x5mm_P0.65mm','2OUT 1OUT V+ 1IN- 1IN+ 2IN- 2IN+ 3IN- 3IN+ 4IN- 4IN+ V- 4OUT 3OUT',[F,F,V,I,'MLIMIT','MFLOOR',I,'MRC',H,H,'MDELAY',G,W,W],(17,12))
add('U962','TMUX1204DGSR',SO+'MSOP-10_3x3mm_P0.5mm','A0 S1 GND S3 EN VDD S4 D S2 A1',[W,'MT1',G,'MT3',V,V,'MT4','MLIMIT','MT2',M],(16,5))
add('U963','REF3425IDBVR',SOT+'SOT-23-6','GND_F GND_S EN IN OUT_S OUT_F',[G,G,V,V,REF,REF],(7,17))
cp(973,V,G,4,17);add('C974','1u 16V X7R','Capacitor_SMD:C_0603_1608Metric','1 2',[REF,G],(5,19),'GRM188R71C105KA12D')
rr(962,'619R',G,'MT1',22,2,'619R',1);rr(963,'48.7R','MT1','MT2',22,3,'48R7',1);rr(964,'40.2R','MT2','MT3',22,4,'40R2',1);rr(965,'40.2R','MT3','MT4',22,5,'40R2',1);rr(966,'252R','MT4',REF,22,6,'252R',1)
rr(967,'10k',M,G,12.7,1.8,'10K');rr(968,'10k',I,G,8.9,13.2,'10K');rr(969,'100k',REF,'MFLOOR',11.3,16,'100K');rr(970,'10k','MFLOOR',G,11.3,17,'10K')
# nPOR clears counter only on rail loss, NOT when ARM toggles or a motor fault occurs.
add('U964','SN74HC161PWR',SO+'TSSOP-16_4.4x5mm_P0.65mm','CLR_N CLK A B C D ENP GND LOAD_N ENT QD QC QB QA RCO VCC',[POR,'MCLK',V,G,V,G,V,G,'MSLOT_N',V,None,None,None,None,SLOT,V],(27,11))
add('Y960','SiT1534AI-J4-DCC-00.001','Motor:SiT1534-J','NC GND CLK VDD',[None,G,'MCLK',V],(29.5,4))
add('U965','SN74LVC1G04DBVR',SOT+'SOT-23-5','NC A GND Y VCC',[None,SLOT,G,'MSLOT_N',V],(29,17))
# RCO at count 15, next clock loads count 5. 11s cadence. RC terminates even on stopped-high oscillator.
rr(971,'1.3M',SLOT,'MRC1',22,15,'1M3');rr(979,'1.3M','MRC1','MRC2',22,16,'1M3');rr(980,'1.3M','MRC2','MRC',22,17,'1M3')
# A deliberately late rising edge and fast falling edge provide allowance for U905 and C911 discharge.
rr(981,'330k',SLOT,'MDELAY',25,17,'330K');add('C972','100nF C0G 5%','Capacitor_SMD:C_1206_3216Metric','1 2',['MDELAY',G],(22,26),'C1206C104J5GACTU');rr(982,'330R','MDR','MDELAY',24,19,'330R');add('D961','1N4148WS-7-F','Diode_SMD:D_SOD-323','K A',[SLOT,'MDR'],(22,20))
for i in range(4):add('C'+str(960+i),'100nF C0G 5%','Capacitor_SMD:C_1206_3216Metric','1 2',['MRC',G],(16+i*4.3,22),'C1206C104J5GACTU',90)
rr(972,'10k',V,H,21.8,17,'10K',1);rr(973,'10k',H,G,21.8,18,'10K',1);rr(974,'4.7k',V,W,18.5,17,'4K7');rr(975,'4.7k',V,F,16.4,16.5,'4K7')
add('U966','TLV803EA29DBZR',SOT+'SOT-23','GND RESET_N VDD',[G,POR,V],(4,23))
rr(976,'4.7k',V,POR,2.2,20.5,'4K7');add('D960','BAT54WS-7-F','Diode_SMD:D_SOD-323','K A',[POR,F],(8.6,21))
add('U967','SN74LVC1G74DCUR',SO+'VSSOP-8_2.3x2mm_P0.5mm','CLK D QB GND Q CLR_N PRE_N VCC',[A,V,None,G,'MARMED',F,V,V],(8,27))
add('U968','SN74LVC1G08DBVR',SOT+'SOT-23-5','A B GND Y VCC',[A,'MARMED',G,Q,V],(3,29))
# These high-impedance gate copies of baseline Q903.1/Q904.1 also clear the local latch,
# so a guarded shed cannot auto-restart an ARM line left high. No 5V logic into host pins.
for r,n,x in [('Q960','G9_SHED',11.5),('Q961','G9_CORE_OFF',15.5)]:add(r,'2N7002-7-F',SOT+'SOT-23','G S D',[n,G,F],(x,31))
rr(977,'10k',A,G,10,30,'10K');rr(978,'10k',Q,G,3,32,'10K')
for n,x,y in [(964,4,8),(965,13.3,9),(966,17,2),(967,24.1,8),(968,30.8,15),(969,4,25),(970,6.5,25),(971,3,26.6)]:cp(n,V,G,x,y)
for n,net,x,y,size in [(960,IN,2,3.365,2),(961,OUT,12,4.635,2),(962,A,11,32,1),(963,Q,1.2,31.5,1),(964,M,12,1,1),(965,V,5,32,1),(966,G,7,32,1),(967,I,5,14,1),(968,W,19,19,1),(969,'G9_SHED',13,32.5,1),(970,'G9_CORE_OFF',16.8,32.5,1),(971,F,15.5,30.5,1)]:tp(n,net,x,y,size)
