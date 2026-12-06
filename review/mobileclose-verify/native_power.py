"""Constant-power envelope at three delivered converter input pairs; apply newly extracted hot-path resistances once. All non-copper resistances here are commissioning hypotheses."""
import json,math
from pathlib import Path
VIN,ETA,BYPASS=9.70,.85,.040

def loads(host,core,motor):
    powers=(5.50*host,5.25*core,12.25*(motor+.045));h,c,m=[p/(VIN*ETA) for p in powers];r=h+c+m
    return dict(host_in_A=h,core_in_A=c,motor_in_A=m,F500_A=h+c,R934_A=r,J201_A=r+BYPASS,loss_U635_U500_U510_W=[p*(1/ETA-1)for p in powers])

def rms(a,b):return math.sqrt(.9*a*a+.1*b*b)

def build(w):
    paths=json.loads((w/'path.15.json').read_text());ports=json.loads((w/'ports.075.json').read_text());assert paths['board_sha256']==ports['board_sha256'];r={n:v['copper_mohm']*.001 for n,v in paths['case'].items()};k=(r['run_f500']+r['run_servo']-r['run_cross'])/2;assert 0<=k<min(r['run_f500'],r['run_servo']);rows=[];allocation={}
    for mode,host,core,mn,mp in [('mobile',.85,3.65,2.5,3),('usb7',3.561,3.439,1.4,2),('mobile-max-host',3.561,.939,2.5,3),('forbidden-both-full',3.561,3.439,2.5,3),('both-host-faults',5.205,3.439,1.4,2)]:
        ii=[loads(host,core,m)['J201_A'] for m in (mn,mp)];allocation[mode]=dict(steady_A=ii[0],brief_A=ii[1],repeating_10s_RMS_A=rms(*ii))
        if mode not in ('mobile','usb7'):continue
        for ph,m in [('steady',mn),('brief',mp)]:
            row=loads(host,core,m);f=row['F500_A'];s=row['R934_A'];i=row['J201_A'];j=row['motor_in_A'];xf=f*r['run_f500']+j*k;xm=j*r['run_servo']+f*k
            # Raw return before opposed FETs, NC make, upstream sensor and shared positive runs. Separately solve load returns in native multiport network.
            raw=i*(.00205+.005+.005+r['raw_neg']+r['shunt_low']+r['common_drain']);common=raw+i*(.010+.005+r['feed_to_com']+r['NC_idealdiode'])+s*(r['protect']+.018+r['run_in']+.0050775)
            z=[v for v in ports['rows']if v['mode']==mode and v['phase']==ph];assert len(z)==4;hi=lambda n:max(v[n]for v in z);dz={n:common+xf+f*.015+hi('VIN_'+n+'_pos_drop')+max(0,hi('GND_return_'+n+'_vs_Q202')) for n in ('U635','U500')};dz['U510']=common+xm+max(0,hi('GND_return_U510_vs_Q202'));j800=11.75-(m+.045)*(r['servo_out_pre']+.045+r['motor_to_force'])-m*(.01014+r['force_to_motor'])-max(0,hi('GND_return_J800_vs_U510'))
            row.update(mode=mode,phase=ph,motor_A=m,required_J201_loaded_V={n:VIN+x for n,x in dz.items()},required_pack_loaded_posts_V=max(dz.values())+VIN+i*.030,J800_lower_V_sensitivity=j800,far_end_example_V_0p11_shared_0p18_branch_at_0p9A=j800-.11*m-.18*.9,far_end_lower_V_single_100mohm=j800-.10*m,K301_hot_W=i*i*.010,Q900_hot_W=s*s*.018,F500_hot_W=f*f*.015,R934_W=s*s*.0050775,R930_W=m*m*.01014,common_RUN_plane_W=f*xf+j*xm);rows.append(row)
    return dict(native=paths['board_sha256'],mode_rows=rows,allocation=allocation,mixed_RUN_transfer_mohm=k*1000,assumed_hot_ohms=dict(external_pair_plug=.020,HF1_HH1=.010,K301=.010,Q301=.005,Q201=.005,Q202=.005,R201=.00205,Q900=.018,R934=.0050775,F500=.015,U905=.045,R930=.01014),prospective_fault_A=None,release=False)
