"""Design inputs for the native audio sheet and fitted/population variant. License: see SOURCES.md."""
from uuid import uuid5,NAMESPACE_URL
uid=lambda s:str(uuid5(NAMESPACE_URL,'tidyboard:audio-select:v1:'+s))
sheetid=uid('sheet'); project='hardware/audio-select';rootid='c0ff6298-3bc0-45c7-9f5b-319c9f0b6639'
R='Resistor_SMD:R_0402_1005Metric'; C='Capacitor_SMD:C_0402_1005Metric'; C6='Capacitor_SMD:C_0603_1608Metric'; FB='Inductor_SMD:L_0603_1608Metric'; parts={}
def part(ref,sym,mpn,val,fp,nets,sx,sy,px,py,angle=0,dnp=False):
 parts[ref]=dict(sym=sym,mpn=mpn,val=val,fp=fp,nets=dict(zip(map(str,range(1,len(nets)+1)),nets)),schem=(sx,sy),seed=(px,py,angle),dnp=dnp)
part('U1000','Analog_Switch:TMUX1574PW','TMUX1574DYYR','TMUX1574DYY','Package_SO:Texas_DYY0016A_TSOT-23-16_2x4.2mm_P0.5mm',['AUD_SELECT','J105_CLK','AUD_BCLK','GPIO18','J105_WS','AUD_WS','GPIO19','GND','GPIO20','AUD_RX','J105_RX','GPIO21','AUD_TX','J105_TX','GND','+3V3'],64,65,108,123)
part('U1001','Sensor_Audio:ICS-43434','ICS-43434','ICS-43434','Sensor_Audio:InvenSense_ICS-43434-6_3.5x2.65mm',['MIC_WS','GND','GND','MIC_BCLK','MIC_1V8','MIC_SD'],216,63,110,158)
part('U1002','Audio:MAX98357A','MAX98357AETE+','MAX98357AETE+','Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm',['AUD_TX',None,'GND','GPIO17',None,None,'+3V3','+3V3','BTL_RAW_P','BTL_RAW_N','GND',None,None,'AUD_WS','GND','AUD_BCLK','GND'],209,157,106,137)
part('J1000','Connector_Generic_MountingPin:Conn_01x02_MountingPin','SM02B-SRSS-TB(LF)(SN)','SPK 8ohm BTL','Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal',['SPK_N','SPK_P'],350,164,100.5,136,-90);parts['J1000']['nets']['MP']='GND'
for i,mpn,val,fp,a,b,sx,sy,x,y,ang in [
 (0,'GRM155R71C104KA88D','100n',C,'+3V3','GND',44,120,110,122,0),
 (1,'GRM155R71C104KA88D','100n',C,'MIC_1V8','GND',185,104,111.4,156,90),
 (2,'GRM155R61A105KE15D','1u',C,'MIC_1V8','GND',213,104,112.6,156,90),
 (3,'GRM155R71C104KA88D','100n',C,'+3V3','GND',177,201,106.6,139.8,0),
 (4,'GRM188R60J106ME47D','10u',C6,'+3V3','GND',205,201,106.6,141.0,0),
 (5,'GRM1555C1H221JA01D','220p',C,'SPK_P','GND',298,205,103.7,135,90),
 (6,'GRM1555C1H221JA01D','220p',C,'SPK_N','GND',329,205,103.7,137,90)]:part('C'+str(1000+i),'Device:C',mpn,val,fp,[a,b],sx,sy,x,y,ang)
for i,val,mpn,a,b,sx,sy,x,y,ang in [
 (0,'0R AUDIO SELECT (DNP)','RC0402JR-070RL','+3V3','AUD_SELECT',73,120,110.8,125,0),
 (1,'10k','RC0402FR-0710KL','AUD_SELECT','GND',109,120,109.7,125,90),
 (2,'100k','RC0402FR-07100KL','AUD_BCLK','GND',66,165,106,123,90),
 (3,'100k','RC0402FR-07100KL','AUD_WS','GND',104,165,106,125,90),
 (4,'68R','RC0402FR-0768RL','RX_RESTORED','AUD_RX',265,65,109,155.5,0),
 (5,'47k','RC0402FR-0747KL','MIC_SD','GND',285,104,109,154.3,0),
 (6,'750R MUTE','RC0402FR-07750RL','GPIO17','GND',238,201,108.5,137.8,0),
 (7,'100k','RC0402FR-07100KL','AUD_TX','GND',141,165,108.5,135.8,0)]:part('R'+str(1000+i),'Device:R',mpn,val,R,[a,b],sx,sy,x,y,ang,i==0)
for i,pol in enumerate('PN'):part('FB'+str(1000+i),'Device:FerriteBead','BLM18PG121SN1D','120R@100MHz',FB,['BTL_RAW_'+pol,'SPK_'+pol],277+35*i,160,104,135.6+2*i,0)
part('U1003','Regulator_Linear:LP5907MFX-1.2','LP5907MFX-1.8/NOPB','LP5907MFX-1.8','Package_TO_SOT_SMD:SOT-23-5',['+3V3','GND','+3V3',None,'MIC_1V8'],455,65,176,159)
part('U1004','AudioLocal:ClockBuffer','SN74LVC2G34DCKR','SN74LVC2G34','Package_TO_SOT_SMD:SOT-363_SC-70-6',['AUD_BCLK','GND','AUD_WS','MIC_WS','MIC_1V8','MIC_BCLK'],455,125,173,162)
part('U1005','Comparator:TLV3501AIDBV','TLV3501AIDBVR','TLV3501AIDBVR','Package_TO_SOT_SMD:SOT-23-6',['MIC_MID','GND','MIC_SD','+3V3','RX_RESTORED','GND'],455,194,177,162)
for i,rail,sx,sy,px,py in [(7,'+3V3',494,64,178.5,159),(8,'MIC_1V8',526,64,175,157),(9,'MIC_1V8',496,125,174.5,162),(10,'+3V3',495,194,177.5,164)]:
 part('C'+str(1000+i),'Device:C','GRM188R71A225KE15D' if i in (7,8) else 'GRM155R71C104KA88D','2.2u' if i in (7,8) else '100n',C6 if i in (7,8) else C,[rail,'GND'],sx,sy,px,py)
for i,rail,ret,sy,py in [(8,'MIC_1V8','MIC_MID',185,164.5),(9,'MIC_MID','GND',216,165.5)]:part('R'+str(1000+i),'Device:R','RC0402FR-07820RL','820R',R,[rail,ret],530,sy,176,py)
external={'GPIO17','GPIO18','GPIO19','GPIO20','GPIO21','GND','+3V3','J105_CLK','J105_WS','J105_RX','J105_TX'}
mov={'GPIO18':'J105_CLK','GPIO19':'J105_WS','GPIO20':'J105_RX','GPIO21':'J105_TX'}
