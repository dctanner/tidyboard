#!/usr/bin/env python3
"""Component-level feasibility screens. A computed target is never a hot-board or CAM pass."""
import argparse,csv,itertools,json,math,re
from pathlib import Path
from statistics import mean
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'hardware/guard/tools'))
from pack_contract import evaluate

def csvrows(p):
    with p.open() as f:return list(csv.DictReader(f))

def need(ok,msg):
    if not ok:raise ValueError(msg)

def calc(d):
    b={x['ref']:x for x in csvrows(d/'bom-per-ref.csv')}; pads=csvrows(d/'lands.csv'); n={(x['ref'],x['pad']):x['net'] for x in pads}; hits=[]
    def tree(net,pins):
        for t in pins.split():
            r,i=t.split('.');need(n[r,i]==net,'pin contract '+t+' != '+net);hits.append((t,net))
    def bat(net,pins):tree('/battery/'+net,pins)
    bat('RAW_NEG','J201.1 R201.1 U201.9 U201.16 U201.20 U201.23 U201.24 J203.4');bat('RAW_POS','J201.2 F201.1');bat('FUSED_POS','F201.2 K301.11 R210.1');bat('RUN','K301.12 Q301.3 U301.3 U301.6');bat('CHARGE_BAT','K301.14');bat('ADAPTER','J401.1 R301.1 Q101.2');bat('AC_SOURCE','Q101.3 Q102.3');bat('AC_GATE','Q101.1 Q102.1');bat('SHUNT_LOW','R201.2 Q201.3 R216.1');bat('FET_D','Q201.2 Q202.2');bat('TS_CHG','J203.1 U101.10');bat('TS_BMS','J203.3 R208.2 U201.18');bat('VTB','U201.19 R208.1');bat('VREF','U101.12 U101.14');bat('VC3','U201.3 U201.4 U201.5 R214.2');bat('VC2','U201.6 R213.2');bat('VC1','U201.7 R212.2');bat('VC0','U201.8 R211.2');bat('BMS_SRP','U201.10 R215.2');bat('BMS_SRN','U201.11 R216.2');bat('DSG','U201.12 R202.1');bat('CHG','U201.13 R204.1');bat('IBAT_P','U101.16');bat('IBAT_N','U101.15');bat('IAD_P','U101.6');bat('IAD_N','U101.5');
    for i in range(4):bat('TAP'+str(i),f'J202.{i+1} R{211+i}.1')
    tree('GND','J401.2 J203.2 Q202.3 U101.22 U101.23 U101.25 U301.2 U500.3 U530.8 U530.12 U530.21 U905.4 U905.8 R921.2 C911.2 D902.2 J800.1 U802.3 U12.3');tree('+PACK_PROTECTED','U301.4 Q301.2 J301.1 Q900.3');tree('+PACK_RUN','Q900.2 U510.7 F500.1');tree('BUCK_VIN','F500.2 U500.2');tree('TRIM5','U500.5 R500.1');tree('+5V','U500.4 U12.2 U22.30 U530.2 U530.3 U530.4 U530.5 U530.7 '+' '.join(f'CN1.{i}' for i in range(57,63)));tree('P0_VBUS','U530.14 U530.15 J530.A4 J530.A9 J530.B4 J530.B9');tree('P0_RTN','U530.9');tree('P0_REF','U530.10');tree('P0_CC1','U530.11 J530.A5');tree('P0_CC2','U530.13 J530.B5');tree('H1_VBUS','U12.5 C53.1 J611.A4 J611.A9 J611.B4 J611.B9');tree('OCC1','U22.2 J611.A5');tree('OCC2','U22.1 J611.B5');tree('SS_VBUS_GATE','U12.1');tree('Net-(U12-ILIM)','U12.4');tree('VBUS_EN','U530.6 CN2.95');tree('+12V_SERVO','U905.5');tree('SERVO_12V_SW','U905.6 J800.2 R921.1 C911.1 D902.1 U802.2');tree('G9_EN12','U905.1');tree('G9_OV12','U905.2');tree('G9_OCT','U905.10');tree('G9_DELAY','U902.8');tree('G9_CLEAR','U902.2 U902.14 U903.1 U904.2');tree('G9_SHED','U903.8');
    rails=[p for p in pads if p['ref']=='CN1' and p['net']=='+5V'];need(len(rails)==6,'CM5 rail count');need(b['J301']['population']=='DNP','guard bypass');need(set(net for (r,i),net in n.items() if r=='J610' and i in ('A4B9','B4A9'))=={'SERVICE_VBUS_ISO'},'service backfeed');need({r for (r,i),net in n.items() if net=='SERVICE_VBUS_ISO'}=={'J610'},'service backfeed path')
    def val(r):
        m=re.match(r'([0-9.]+)\s*([kMm]?)',b[r]['value']);return float(m[1])*{'':1,'k':1e3,'M':1e6,'m':.001}[m[2]]
    def rs(r): # µ/m symbols in CAD mΩ and 15m notation both parsed above
        return val(r)
    def curr(top,bot,sh,acc):
        arr=[vref*rb/(rt+rb)/(20*r)*k for rt,rb,r,vref,k in itertools.product(*[(v*.99,v*1.01) for v in (rs(top),rs(bot),rs(sh))],(3.267,3.333),(1-acc,1+acc))];return [min(arr),max(arr)]
    def ts(ntc,r1,r2):
        parallel=1/(1/ntc+1/r2) if ntc else 0;return parallel/(r1+parallel)
    def batt(i,a):return [i*(1-a)/(rs('R201')*1.01),i*(1+a)/(rs('R201')*.99)]
    r=rs('R500');vout=.591+1182/r; rmin=.999*r;rmax=1.001*r
    tree('+PACK_PROTECTED','R904.1 R907.1');tree('GND','R905.2 R908.2');tree('G9_HARD_IN','R904.2 R905.1 R906.1 U902.5');tree('G9_WARN_IN','R907.2 R908.1 R909.1 U902.7');tree('G9_CLEAR','R906.2 U903.1');tree('G9_WARN_OK','R909.2 U903.2 U903.13')
    need([rs(r) for r in ['R905','R908','R906','R909']]==[10000,10000,332000,332000],'guard feedback/reference BOM')
    converter=evaluate(rs('R904'),rs('R907'))
    need(b['CN1']['candidate_mpn']==b['CN2']['candidate_mpn']=='10164227-1004A1RLF','wrong CM5 stack or manufacturer')
    need(len([1 for (ref,_),net in n.items() if ref in ('CN1','CN2') and net=='GND'])==51,'CM5 return count')
    out={
       'pins_checked':len(set(hits)), 'limits_not_measurements':True,
       'usb': {'trim_only_V':[.591+1182/rmax,.591+1182/rmin], 'trim_nominal_V':vout,'simultaneous_current_A':3,'J530_switch_loss_W':1.5**2*.055,'J611_switch_loss_W':1.5**2*.068,'J530_min_at_switch_pin_for_75mV_board_contact_V':4.75+1.5*.055+.075,'J611_min_at_switch_pin_for_75mV_board_contact_V':4.75+1.5*.068+.075,'J530_5V_minus_40mV_trough_V':5-.040-1.5*.055-.075,'J611_5V_minus_40mV_trough_V':5-.040-1.5*.068-.075,'U22_min_VDD5_at_200mA_and_1R25_excl_contact_V':4.75+.2*1.25,'CN1_mean_per_5V_contact_at_5A_A':5/len(rails),'CN1_mean_per_5V_contact_at_2p5A_A':2.5/len(rails),'CN1_catalog_aggregate_before_sharing_derating_A':len(rails)*.3},
       'adapter':{'CV_V_0to85C':[12.6*.995,12.6*1.005],'CV_V_full_spec':[12.6*.993,12.6*1.007], 'Ichg_A':curr('R109','R110','R116',.08),'Iadapter_A':curr('R111','R112','R105',.10),'TS_over_VREF_at_25C':ts(10000,rs('R113'),rs('R114')),'TS_open_min_ratio':ts(math.inf,rs('R113')*1.01,rs('R114')*.99),'TS_short_ratio':0,'coil_V_room_corners':[14.25*324/(324+rs('R301')*1.01),15.75*396/(396+rs('R301')*.99)]},
       'BMS':{'OV_V_0to60C':[4.250-.028,4.250+.026],'UV_V_0to60C':[2.800-.028,2.800+.026],'OCD1_A':batt(.035,.20),'OCD2_A':batt(.060,.20),'SCD_A':batt(.120,.20),'OCC_A':batt(.020,.20),'shunt_W_11A':121*rs('R201'),'Rds_W_each_at_9A_4p5V_25C':81*.0029},
       'servo':{'CC_A':[.048/(rs('R510')*1.01),.052/(rs('R510')*.99)],'blank_s':[2.10*1.286/2.5,3.65*1.741/1.2],'initial_fast_energy_J':.001,'fast_bound_V':math.sqrt(12.25**2+2*.001/.000720)+.2*(.08+.10)+1e-6*.05e6,'bleed_min_A_at_12p25V':12.25/(rs('R921')*1.01),'bleed_max_W_at_12p6V':12.60**2/(rs('R921')*.99),'off_decay_s_12p25_to_1V_no_source_max_C':rs('R921')*1.01*.0012*math.log(12.25)},
       'converter':converter,
       'TO220':{'hole_CAD_mm':min(float(p['drill_x_mm']) for p in pads if p['ref'] in ('Q101','Q102','Q201','Q202','Q301')),'lead_max_diagonal_mm':math.hypot(.90,.47),'TI_example_hole_mm':1.2},
    };(d/'power-corners.json').write_text(json.dumps(out,indent=2)+'\n');return out

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--data',type=Path,default=Path(__file__).resolve().parent/'data');p=a.parse_args();print(json.dumps(calc(p.data),indent=2))
