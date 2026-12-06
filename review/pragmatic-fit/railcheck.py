"""Require the physical CAM partitions, not just the schematic names, to preserve both sides of Q900, F500 and both host source switches and CC orientations. Not a pack-shunt calibration."""
from pathlib import Path
import gzip,json
P=Path(__file__).resolve().parent/'evidence'/'partitions.json.gz'
def check():
 oracle={'/battery/HARNESS_FUSED_POS':'J201.2 K301.11','/battery/RUN':'K301.12 Q301.3','+PACK_PROTECTED':'Q301.2 Q900.3 C303.1 U900.1 J301.1','G9_GATE':'Q900.1','PC_DRAIN':'Q900.2 R934.1','PC_KP':'R934.2 U934.8','PC_KN':'R934.3 U934.7','+PACK_RUN':'R934.4 F500.1 U510.7 C510.1','SERVO_12V_SW':'U905.6 C911.1 R930.1','MC_CABLE':'R930.4 J800.2','MC_KP':'R930.2 U930.8','MC_KN':'R930.3 U930.7','PC_ALERT_N':'U934.6 D934.1 R938.2','PC_CURRENT':'U934.2 U935.3','MC_CLEAR_N':'D934.2 U930.6 U932.4 U931.6','MC_ARMED':'U931.5 R916.1','G9_CLEAR':'U935.4 U903.1','G9_ARM':'U931.1','/battery/RAW_NEG':'J201.1 R201.1','/battery/FET_D':'Q201.2 Q202.2','/battery/CHARGE_BAT':'K301.14 R116.2','BUCK_VIN':'F500.2 U500.2 C500.1 U635.1 U635.16 U635.14 C635.1 C636.1','+5V':'U500.4 C501.1 CN1.57 CN1.58 CN1.59 CN1.60 CN1.61 CN1.62 J102.1 U11.4 J101.1 J101.2','HOST5_REG':'U635.8 U635.9 C637.1 C638.1 C639.1 C640.1 U530.2 U530.3 U530.4 U12.2 U22.30','P0_VBUS':'U530.14 U530.15 J530.A4 J530.A9 J530.B4 J530.B9','H1_VBUS':'U12.5 J611.A4 J611.A9 J611.B4 J611.B9','P0_CC1':'U530.11 J530.A5','P0_CC2':'U530.13 J530.B5','OCC1':'U22.2 J611.A5','OCC2':'U22.1 J611.B5','VBUS_EN':'CN2.95 U530.6 Q601.1','SS_ATT_N':'U22.27 Q602.1','SS_VBUS_GATE':'Q602.3 U12.1'}
 j=json.load(gzip.open(P));listed={}
 for n,pins in oracle.items():
  matches=[c for c in j['components'] if c['labels']==[n]];assert len(matches)==1,n;labelled={'.'.join(k) for k in matches[0]['pins']}; assert set(pins.split())<=labelled,(n,set(pins.split())-labelled);listed[n]=labelled
 for n,group in listed.items():assert all(group.isdisjoint(g) for m,g in listed.items() if m!=n)
 return len(oracle)
if __name__=='__main__':print('Confirmed',check(),'distinct X2/drill copper partitions from harness K301 NC through host VBUS, VCONN and source permission.')
