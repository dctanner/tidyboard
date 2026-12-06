"""Joint constant-current operating screens on the combined native, not a simulator of motor torque or guaranteed converter regulation. Run on power.sh directory."""
from pathlib import Path
import json,math,sys
from limits import static
from safety import motor_corner

def loads(host,other,m,vin=9.70,eta=.85):
 powers=[5.50*host,5.25*other,12.25*(m+.045)];i,j,k=[v/(vin*eta) for v in powers];return dict(host_in_A=i,core_in_A=j,motor_in_A=k,F500_A=i+j,R934_A=i+j+k,J201_A=i+j+k+.040,loss_U635_U500_U510_W=[p*(1/eta-1) for p in powers])
def rms(i,j):return math.sqrt((9*i*i+j*j)/10)
def build(w):
 w=Path(w);paths=json.loads((w/'path.15.json').read_bytes());p=json.loads((w/'ports.075.json').read_bytes());assert paths['board_sha256']==p['board_sha256'];r={n:z['copper_mohm']/1000 for n,z in paths['case'].items()};mutual=(r['run_f500']+r['run_servo']-r['run_cross'])/2 # Rxy from three electrode-pair solves on the same copper
 assert 0<=mutual<min(r['run_f500'],r['run_servo']);ans=[]
 for mode,host,core,m0,m1 in [('mobile',.85,3.65,2.5,3.),('usb7',3.561,3.439,1.4,2.)]:
  for phase,m in [('steady',m0),('brief',m1)]:
   row=loads(host,core,m);sel=[z for z in p['rows'] if z['mode']==mode and z['phase']==phase];assert len(sel)==4;worst=lambda n:max(z[n] for z in sel);i,ic,im,f,s,pack=[row[n] for n in ('host_in_A','core_in_A','motor_in_A','F500_A','R934_A','J201_A')];dz_f=r['run_f500']*f+mutual*im;dz_m=r['run_servo']*im+mutual*f
   # Explicit hypothetical SCREEN (ohms), not manufacturer hot limits: no credit for a favorable return. Includes external Rpair+HF1, contact & negative path, and common-sense device tolerances. No OCV/ESR guess inside pack. Stack copper is independently solved. Sizing sensitivities are not release tests.
   screens={'external_lead_pair_and_contacts':.020,'HF1_plus_holder':.010,'K301_NC':.010,'Q301':.005,'Q201':.005,'Q202':.005,'R201':.00205,'Q900':.018,'R934':.0050775,'F500':.015};x=screens
   raw_to_Q202=pack*(x['R201']+x['Q201']+x['Q202']+r['raw_neg']+r['shunt_low']+r['common_drain']);j201_q900=pack*(x['K301_NC']+x['Q301']+r['feed_to_com']+r['NC_idealdiode'])+s*r['protect'];common=j201_q900+raw_to_Q202+s*(x['Q900']+r['run_in']+x['R934']);drops={'U635':common+dz_f+f*x['F500']+worst('VIN_U635_pos_drop')+max(0,worst('GND_return_U635_vs_Q202')),'U500':common+dz_f+f*x['F500']+worst('VIN_U500_pos_drop')+max(0,worst('GND_return_U500_vs_Q202')),'U510':common+dz_m+max(0,worst('GND_return_U510_vs_Q202'))}
   sh= .01005;pre=(m+.045)*(r['servo_out_pre']+.045+r['motor_to_force']);post=m*(sh+r['force_to_motor']);motor_terminal=11.75-pre-post-max(0,worst('GND_return_J800_vs_U510'));row.update(mode=mode,phase=phase,motor_A=m,R934_W=s*s*x['R934'],R930_W=m*m*sh,K301_hot_W=pack*pack*x['K301_NC'],Q900_hot_W=s*s*x['Q900'],F500_hot_W=f*f*x['F500'],common_RUN_plane_W=f*dz_f+im*dz_m,J800_lower_V_sensitivity=motor_terminal,far_end_lower_V_with_100mohm=motor_terminal-.10*m,measured_hot_resistance_screen_ohm=x,required_J201_loaded_V={k:9.70+v for k,v in drops.items()},required_pack_loaded_posts_V=max(drops.values())+9.70+pack*(x['external_lead_pair_and_contacts']+x['HF1_plus_holder']),max_admissible_pack_internal_R=None,hot_reference_F500_drop_V=dz_f+f*x['F500'],return_offsets_V={n:worst(n)for n in ('GND_return_U635_vs_Q202','GND_return_U500_vs_Q202','GND_return_U510_vs_Q202','GND_return_J800_vs_U510')});ans.append(row)
 records={}
 for mode,h,c,m0,m1 in [('mobile-example',.85,3.65,2.5,3.),('mobile-max-host-sensitivity',3.561,.939,2.5,3.),('usb',3.561,3.439,1.4,2.),('forbidden-both-full',3.561,3.439,2.5,3.),('host-current-limit-not-a-grant',5.205,3.439,1.4,2.)]:
  ij=[loads(h,c,m)['J201_A'] for m in (m0,m1)];records[mode]=dict(steady_A=ij[0],one_second_A=ij[1],ten_second_RMS_A=rms(*ij))
 return dict(native=p['board_sha256'],mixed_RUN_transfer_mohm=1000*mutual,input_assumptions='9.70 V delivered across each converter input, separate eta>=.85; AON <=.040 A. 5.50/5.25/12.25 V power ceilings. Loaded battery terminal, not OCV. Actual pack SKU/ESR/interrupt and max component R over life unknown. Ground offsets from distributed-return solver; non-negative for droop floors. Source-loop sensitivity excludes switching/resonance/inrush and reverse. Motor rail is 11.75 V across R510.2 and U510.9 before U905, assume .045 ohm U905 hot; branch return/harness model not seven independent branches.',mode_rows=ans,allocation=records,pack_static=static(),cable_trip_A=motor_corner(),burst_ticket_present=False,sliding_RMS_present=False,release=False)
if __name__=='__main__':print(json.dumps(build(sys.argv[1]),indent=1))
