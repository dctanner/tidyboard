#!/usr/bin/env python3
"""Check ordered pin roles on native polarized parts; produce candidate-side witness
coordinates. This is not a placement-machine rotation or physical harness test.
"""
import argparse,csv,json
from pathlib import Path
from revision import ECO
from overlay import K,require,sha,vec
# Ordered pin one / pin two. +3V3 on the imported YLED symbol is the ANODE;
# using KiCad LED pin numbering indiscriminately would reverse the indicators.
POLAR={
 'C510':('+PACK_RUN','GND'),'C526':('S_PRE','GND'),'C53':('H1_VBUS','GND'),'C530':('P0_BULK','GND'),'C911':('SERVO_12V_SW','GND'),
 'D101':('/battery/VBIAS','/battery/ADAPTER'),'D102':('/battery/STAT','/battery/LED_A'),'D800':('/servo/BIAS_K','/servo/BIAS_3V3'),'D801':('/servo/SERVO_DATA','GND'),'D900':('G9_DISCH','G9_DELAY'),'D901':('+12V_SERVO','GND'),'D902':('SERVO_12V_SW','GND'),
 'LED1':('+3V3','Net-(LED1--)'),'U14':('+3V3','Net-(U14--)'),
 'J201':('/battery/RAW_NEG','/battery/RAW_POS'),'J401':('/battery/ADAPTER','GND'),'J800':('GND','SERVO_12V_SW','/servo/SERVO_DATA')}
def check(work):
    meta=json.loads((work/'coverage.json').read_bytes());board=work/'assembled.kicad_pcb';require(sha(board)==meta['assembled_sha256'],'changed overlay');b=K.LoadBoard(str(board));out=[]
    ordered=dict(POLAR)
    if meta['board_sha256']==ECO:ordered['J201']=('/battery/RAW_NEG','/battery/HARNESS_FUSED_POS')
    for ref,nets in sorted(ordered.items()):
        f=b.FindFootprintByReference(ref);roles=(['positive','negative'] if ref.startswith('C') else ['anode','cathode'] if ref in ('LED1','U14') else ['data/IO','ground'] if ref=='D801' else ['cathode','anode'] if ref.startswith('D') else {'J201':['pack negative','pack positive'],'J401':['adapter positive','ground'],'J800':['ground','switched positive','data']}[ref]);
        for i,(n,role) in enumerate(zip(nets,roles),1):
            p=[p for p in f.Pads() if p.GetNumber()==str(i)];require(len(p)==1 and p[0].GetNetname()==n,f'{ref}.{i}: indexed polarity/function mismatch');x,y=vec(p[0].GetPosition());out.append(dict(ref=ref,pad=i,role=role,net=n,face='bottom' if f.IsFlipped() else 'top',x_mm=x,y_mm=y))
    with (work/'polarity.csv').open('w',newline='') as dst:
        w=csv.DictWriter(dst,list(out[0]),lineterminator='\n');w.writeheader();w.writerows(out)
    print('Native pin-role witnesses:',len(out),'(D301 bidirectional TVS; no artificial polarity asserted)')
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--work',type=Path,required=True);check(**vars(ap.parse_args()))
