"""Electrical pin maps and block-local placement, mm. Pin numbers are package pads, top view."""
from dataclasses import dataclass
@dataclass
class Part:
    ref:str; value:str; fp:str; pins:list; xy:tuple; rot:int=0
G='GND'; PACK='+PACK_PROTECTED'; V5='+5V_CM5'; V12='+12V_SERVO'; EN='CM5_VBUS_EN'
P={}; blocks={}; sizes={'rail5':(32,24),'servo12':(39,30),'usbhosts':(51,24)}
def put(ref,val,fp,names,nets,xy,rot=0,nums=None):
    assert len(names)==len(nets)
    P[ref]=Part(ref,val,fp,list(zip(map(str,nums or range(1,len(nets)+1)),names,nets)),xy,rot)
def cp(ref,val,size,a,b,x,y,r=0):
    fp=('Capacitor_SMD:CP_Elec_'+size[1:]) if size.startswith('E') else 'Capacitor_SMD:C_'+{'04':'0402_1005Metric','06':'0603_1608Metric','12':'1206_3216Metric','1210':'1210_3225Metric'}[size]
    put('C'+str(ref),val,fp,['+','−'] if size.startswith('E') else ['1','2'],[a,b],(x,y),r)
def rp(ref,val,a,b,x,y,r=0,size='0402_1005Metric'):
    put('R'+str(ref),val,'Resistor_SMD:R_'+size,['1','2'],[a,b],(x,y),r)
def tp(ref,net,x,y,pad=3):
    put('TP'+str(ref),net,'TestPoint:TestPoint_Pad_'+str(pad)+'.0x'+str(pad)+'.0mm',['JOIN'],[net],(x,y))
def end(name):
    blocks[name]=P.copy(); P.clear()
# Rail local pads are merge ports, not external service power connectors.
put('U500','OKR-T/10-W12-C','OutputParts:OKR-T10-W12',['ON','VIN','GND','VOUT','TRIM'],[None,'BUCK_VIN',G,V5,'TRIM5'],(16,10))
put('F500','10A fast 0451010.MRL','Fuse:Fuse_Littelfuse-NANO2-451_453',['1','2'],[PACK,'BUCK_VIN'],(6,5))
cp(500,'22u 50V X7R','1210','BUCK_VIN',G,13.3,15.4,-90)
cp(501,'22u 16V X7R','1210',V5,G,19.4,15.4,90)
rp(500,'264R 0.1%','TRIM5',G,22.5,12.1,180,'0603_1608Metric')
tp(500,PACK,2.7,8); tp(501,G,15.8,18); tp(502,V5,27,10)
end('rail5')
# TPS552892EVM-111 power train (not a buck-only shortcut). 15 mOhm = 3.33 A nominal CC.
put('U510','TPS552892RYQR','OutputParts:RYQ0021A',['EN','MODE','PG','CC','SYNC','FSW','VIN','SW1','PGND','SW2','VOUT','ISP','ISN','FB','COMP','CDC','AGND','VCC','BOOT2','BOOT1','EXTVCC'],['S_EN','S_VCC',None,None,G,'S_FSW',PACK,'S_SW1',G,'S_SW2','S_PRE','S_ISP','S_ISN','S_FB','S_COMP',None,G,'S_VCC','S_BOOT2','S_BOOT1',None],(18,14))
put('L510','4.7uH XAL7070-472MEB','Inductor_SMD:L_Coilcraft_XAL7070-XXX',['1','2'],['S_SW1','S_SW2'],(18,6.55))
cp(510,'68u 50V EEHZA1H680P','E8x10',PACK,G,5.5,15,90)
for i,(x,y) in enumerate([(10,16.5),(12.3,16.5)]):cp(511+i,'10u 50V X7R','12',PACK,G,x,y,-90)
cp(513,'1u 50V','06',PACK,G,14.35,16.4,-90); cp(514,'100n 50V','04',PACK,G,16.9,16.45); cp(515,'100n 50V','04',PACK,G,16.9,11.5)
cp(516,'100n 50V','06','S_BOOT1','S_SW1',14.4,11.6,90); cp(517,'100n 50V','06','S_SW2','S_BOOT2',22,11.6,90)
cp(518,'4.7u 16V','06','S_VCC',G,23,14.2); cp(519,'100n','04','S_VCC',G,22.8,15.6)
cp(520,'100n 50V','04','S_PRE',G,19.25,16.45); cp(521,'100n 50V','04','S_PRE',G,19.3,11.5); cp(522,'1u 50V','06','S_PRE',G,21.5,17,-90)
for i,(x,y) in enumerate([(24.1,18),(26.4,18),(28.7,18)]):cp(523+i,'10u 50V X7R','12','S_PRE',G,x,y,-90)
cp(526,'100u 35V EEHZK1V101XP','E6.3x5.8','S_PRE',G,33,13,90); cp(527,'1u 50V','06',V12,G,33.3,22,90)
rp(510,'15m 1% 1W','S_PRE',V12,29.8,22,0,'1206_3216Metric'); rp(511,'10R','S_PRE','S_ISP',25.2,21); rp(512,'10R',V12,'S_ISN',25.2,22.3); cp(528,'100n','04','S_ISP','S_ISN',22.7,21.8,90)
rp(513,'102k','S_FEED','S_FB',23,24);rp(514,'11.3k','S_FB',G,20.7,24);rp(515,'49.9R',V12,'S_FEED',26.2,24)
rp(516,'15k','S_COMP','S_RC',25,12);cp(529,'4700p','04','S_RC',G,27,12);cp(530,'100p','04','S_COMP',G,25,13.3)
rp(517,'49.9k','S_FSW',G,14,19.2);rp(518,'147k',PACK,'S_EN',12.3,13.8);rp(519,'115k','S_EN',G,12.3,12.6);cp(531,'100n','04','S_EN',G,12.3,11.5)
tp(510,PACK,5,22.5);tp(511,G,11,24);tp(512,V12,35.7,24)
end('servo12')
# Native USB2 companions; 2 distinct attach engines, not passive Rp-only power.
for i,(x,off) in enumerate([(12,0),(36,10)]):
    n=530+off; pre='P'+str(i)+'_'; vb=pre+'VBUS'; dp='USB3'+str(i)+'_D_P';dm='USB3'+str(i)+'_D_N';c1=pre+'CC1';c2=pre+'CC2';ref=pre+'REF';ret=pre+'RTN'
    put('U'+str(n),'TPS25810RVCR','Package_DFN_QFN:Texas_RVC0020A_WQFN-20-1EP_3x4mm_P0.5mm_EP1.6x2.6mm',['nFAULT','IN1','IN1','IN2','AUX','EN','CHG','CHG_HI','REF_RTN','REF','CC1','GND','CC2','OUT','OUT','DEBUG','AUDIO','POL','UFP','LD_DET','EP'],[None,V5,V5,V5,V5,EN,V5,G,ret,ref,c1,G,c2,vb,vb,None,None,None,None,None,G],(x-6.3,10.8))
    r=pre+'BULK';rp(n,'0.10R 0.25W',V5,r,x-6.5,5.3,0,'1206_3216Metric');put('C'+str(n),'220u 10V 10TPB220ML','Capacitor_Tantalum_SMD:CP_EIA-7343-31_Kemet-D',['+','−'],[r,G],(x+1.6,4.7))
    cp(n+1,'10u 16V X7R','12',V5,G,x-9.3,9.8,-90);cp(n+2,'100n','04',V5,G,x-8.6,12,-90);cp(n+3,'4.7u 16V','06',vb,G,x-6.9,16.4)
    rp(n+1,'100k 1%',ref,ret,x-6.05,14.1,180)
    nums='A1 A4 A5 A6 A7 A8 A9 A12 B1 B4 B5 B6 B7 B8 B9 B12 SH'.split();labs='GND VBUS CC1 D+ D- SBU1 VBUS GND GND VBUS CC2 D+ D- SBU2 VBUS GND SHIELD'.split()
    put('J'+str(n),'USB4105-GF-A','Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal',labs,[G,vb,c1,dp,dm,None,vb,G,G,vb,c2,dp,dm,None,vb,G,G],(x,20),0,nums)
    put('D'+str(n),'USBLC6-2SC6','Package_TO_SOT_SMD:SOT-23-6',['IO1','GND','IO2','IO2','VBUS','IO1'],[dp,G,dm,dm,vb,dp],(x+2.1,11.8),90)
    tp(n,dp,x+5.4,7.7,1);tp(n+1,dm,x+6.9,7.7,1)
rp(552,'100k',EN,G,22,8);tp(552,EN,22,10,1);tp(553,V5,22.8,20.5);tp(554,G,23.5,14)
end('usbhosts')
# Fine placement after mechanical clearance review. Greedy courtyard relaxation in layout.py
# may move non-fixed parts slightly; all manual copper anchors use the placed pad centres.
for block,coords in {
    'rail5':{'TP500':(2.7,10),'TP501':(16,19),'R500':(23.4,12.1)},
    'servo12':{'C515':(13.4,14.4),'C521':(22.4,16.6),'C516':(14.8,11.3),'C517':(21.2,11.3),'C510':(4.6,15),'C526':(34.4,12.5),'C514':(17.2,17.0),'C520':(19.3,17.0),'C522':(21.8,18.7),'C518':(24.1,14.2),'C519':(24.8,15.6),'TP512':(36.6,25.5)},
    'usbhosts':{'D530':(12,11.7),'D540':(36,11.7),'TP530':(10.75,8.25),'TP531':(13.25,8.25),'TP540':(34.75,8.25),'TP541':(37.25,8.25),'C530':(16.8,4.4),'C540':(40.8,4.4),'C531':(2.3,8.9),'C541':(26.3,8.9),'C532':(2.3,13.1),'C542':(26.3,13.1)}
}.items():
    for r,xy in coords.items():blocks[block][r].xy=xy
blocks['rail5']['C501'].rot=-90
blocks['servo12']['C520'].rot=180
blocks['servo12']['C517'].rot=-90
for r,x in [('R511',28.3375),('R512',31.2625)]:
    blocks['servo12'][r].xy=(x,24.1);blocks['servo12'][r].rot=-90
