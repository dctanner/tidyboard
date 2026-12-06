"""Coupled input, output, shunt, cable, relay and fully bounded time/trajectory checks. No claim of a validated plant."""
from pathlib import Path
import json,sys,re,math,hashlib,itertools,csv
D=Path(__file__).resolve().parent;P=D.parent/'pragmatic-fit';R=D.parents[1];H=R/'hardware/mobileclose-verify';B=hashlib.sha256((H/'tidyboard.kicad_pcb').read_bytes()).hexdigest();W=Path(sys.argv[1]);import native_power as budget
d=budget.build(W);assert d['native']==B
# Both matched griddings, all relevant live connectors and source differential maxima, not just FB / artificial no-assist.
port={};j=json.load(open(W/'dynamic.json'));assert j['board_sha256']==B and len(j['rows'])==1024
for m in ('.075','.15'):
 p=json.load(open(W/f'ports{m}.json'));hi=json.load(open(W/f'ports{m}.json.idle'));assert p['board_sha256']==hi['board_sha256']==B and len(hi['rows'])==384
 rows=[x for x in p['rows'] if x['mode']=='usb7'];assert len(rows)==16 and all(abs(x['host_A']-3.561)<1e-7 and abs(x['other5_A']-3.439)<1e-7 for x in rows)
 port[m]={ph:{k:min(x[k] for x in rows if ph=='all' or x['phase']==ph) for k in ['J530_V','J611_V','VCONN0_V','VCONN1_V','CM5_V']}for ph in ('all','motor-shed','steady','brief')};assert min(port[m]['all'].values())>=4.75
 port[m]['idle_max']={k:max(x[k] for x in hi['rows'])for k in ['J530_V','J611_V','source_differential_V']};assert max(port[m]['idle_max'].values())<=5.5
 port[m]['USB_and_CM5_max_single_contact_A']=[max(max(x[k].values())for x in rows)for k in ('contact_abs_A','CM5_positive_abs_A')]
port['transient_max_V']={k:max(x['max_V'][k] for x in j['rows'])for k in ('BUCK','VFB','J530','J611','VC0','VC1')};assert max(port['transient_max_V'].values())<=5.50
valid={'both-loaded':['J530','J611','VC0','VC1'],'both-attach-limit':[],'J530-retained':['J530','VC0'],'J611-retained':['J611','VC1']};port['valid_min_V']={p:{k:min(x['min_V'][k]for x in j['rows'] if x['profile']==p)for k in ks+['BUCK']} for p,ks in valid.items()};assert all(min(vals.values())>=4.75 for vals in port['valid_min_V'].values())
# All combinations, incl device threshold AND resistance. Guaranteed hardware shutdown > service; not an 8 A clamp.
sg=(-1,1);ext=lambda xs:[min(xs),max(xs)];A=lambda v:[(v/(50*(1+a*.0021))+b*.000112)/(.005*(1+c*.0155))for a,b,c in itertools.product(sg,repeat=3)];early=[];fast=[];slow=[];delay=[];motor=[];life=[];ov=[]
for a,b,c in itertools.product(sg,repeat=3):early+=A(26100*(1+a*.0025)*80e-6*(1+b*.01)+c*.004)
for a,b,c,e,f,g,h,i in itertools.product(sg,repeat=8):
 for age,arr in [(.001,motor),(.06,life)]:arr.append(((19600*(1+a*.0025)*80e-6*(1+b*.01)+c*.004)/(50*(1+e*.0021))+f*.000112)/(.010*(1+g*(.010+.0021+age))))
 ra,rb,rt,rp=20000*(1+a*.0025),90900*(1+b*.0025),301000*(1+c*.0025),10000*(1+e*.02);ref=2.50+f*.020;va=4.95+g*.30;leak=h*.22e-6;vos=i*.006
 ov.append((ref+vos+leak*8050)*(1+40200*(1+a*.0025)/(10000*(1+b*.0025))))
 for rp0 in (0,rp):
  hi=(ref/ra+va/(rt+rp0)+leak)/(1/ra+1/rb+1/(rt+rp0));fast+=A(hi+vos)
  for al in (0,.30):
   gl=1/ra+1/rb+1/rt;lo=(ref/ra+al/rt+leak)/gl;slow+=A(lo+vos);sig=(8.8-.04)*.005*(1-.0155)*50*(1-.0021)-.000112*50*(1+.0021);delay.append(0 if hi+vos<=sig else 2.5e-6/gl*math.log((hi-lo)/(sig-vos-lo)))
assert min(early)>8 and max(early)+.04<8.8 and min(fast)>8 and min(motor)>3 and min(life)<3
analog=dict(R935_early_RUN_A=ext(early),main_fast_RUN_A=ext(fast),main_persistent_RUN_after_ALERT_A=ext(slow),early_whole_pack_possible_A=[min(early),max(early)+.040],RC_only_s_at_8p8_whole_pack=max(delay),cable_trip_screened_A=ext(motor),cable_unscreened_life_A=ext(life),independent_OV_V=ext(ov),U905_low_OVLO_V=(1.183-1.1e-6*9200)*(1+100000*(1-.0025)/(10000*(1+.0025))),U905_hot_ILIM_screen_A=[3.10,3.58],ILIM_screen_not_manufacturer_grade=True,C908_timeout_ms=[.95e-9*1.286/2.5e-6*1000,1.05e-9*1.741/1.2e-6*1000]);assert min(ov)>12.25 and max(ov)<analog['U905_low_OVLO_V']
headers='\n'.join((D/'fw'/f).read_text()for f in ('contract.h','governor.h','epoch.h'));macro=lambda n:int(re.search(r'(?:#define '+n+r'\s+|\b'+n+r'=)(\d+)',headers)[1]);T=5/.9995;t=5/1.0005;age=macro('MON_DECIDE_BY')*.0005/.9995;wd=macro('MAX_WD_US')/1000;tail=macro('MAX_UNLOAD_US')/1000;Hms=2*T+2*wd+tail # through STUCK next frame compare, both watchdog periods + actual load removal
assert Hms<75.1 and macro('FUTURE_FRAMES')*t>=Hms;periods=macro('PEAK');scl=[16e6*q/(16+2*macro('SOURCE_TWBR'))for q in (.9995,1.0005)];assert max(scl)<400000 and age<4.603
reserves={};
for name,slope,ripple,M in [('five_each',macro('FIVE_SLEW_UA_PER_MS'),macro('FIVE_RIPPLE_UA'),'FIVE_DYNAMIC_MA'),('pack',macro('PACK_SLEW'),macro('PACK_RIPPLE_UA'),'PACK_DYNAMIC_MA'),('motor',macro('MOTOR_SLEW'),macro('MOTOR_RIPPLE_UA'),'MOTOR_DYNAMIC_MA')]:
 excursion=slope*Hms+ripple;assert excursion<=1000*macro(M);reserves[name]=dict(abs_slope_uA_ms=slope,pairwise_ripple_uA=ripple,excursion_mA=excursion/1000,guard_mA=macro(M))
time=dict(clock_ppm=500,frame_ms=[t,T],bus_Hz=scl,clocks=738,wire_only_max_ms=738e3/min(scl),commit_deadline_ms=age,age_through_next_commit_ms=T+age,age_through_failure_and_actual_unload_ms=Hms,required_WDT_max_ms=wd,required_actual_current_removal_ms=tail,reserves=reserves,peak_normal_max_ms=(periods+1)*T+tail,peak_clock_failure_max_ms=(periods+1)*T+2*wd+tail,grant_start_spacing_min_ms=macro('SPACING')*t-T);time['physical_start_spacing_min_ms']=time['grant_start_spacing_min_ms']-time['peak_clock_failure_max_ms'];assert time['peak_clock_failure_max_ms']<=1000 and time['physical_start_spacing_min_ms']>=10000
# Rigorously pessimistic caps, both ceilings incl transfer and integer rounding. p = true whole J201 incl bypass, compare at strongest error sides.
C=math.ceil
upper5=lambda a,sg:C((max(0,C(a*(1+sg*.0045)+sg*2))+2)/.9955)+macro('FIVE_DYNAMIC_MA')
upperlocal=lambda i,sg,guard:C((max(0,C(i*(1+sg*.0025)+sg*19))+19)/.9975)+guard
profiles={};
for tag,core,host,m0,m1,fcap,mcaps in [('Mobile target',3650,850,2500,3000,4500,(2500,3000)),('Mobile maximum-host split',939,3561,2500,3000,4500,(2500,3000)),('USB target',3439,3561,1400,2000,7000,(1400,2000)),('Mobile guarded',3590,850,2380,2750,4500,(2500,3000)),('USB guarded',3359,3561,1280,1650,7000,(1400,2000))]:
 p=[1000*budget.loads(host/1000,core/1000,m/1000)['J201_A']for m in (m0,m1)];up=[upperlocal(i-40,1,macro('PACK_DYNAMIC_MA'))+40 for i in p];mot=[upperlocal(i,1,macro('MOTOR_DYNAMIC_MA')) for i in (m0,m1)];five=upper5(core,1)+upper5(host,1);ok=five<=fcap and all(x<=cap for x,cap in zip(mot,mcaps)) and up[0]<=7000 and up[1]<=8000;profiles[tag]=dict(core_host_mA=[core,host],five_high_upper_mA=five,motor_requested_mA=[m0,m1],motor_high_upper_mA=mot,J201_actual_mA=p,J201_high_upper_mA=up,ten_s_actual_rectangular_RMS_A=budget.rms(*(x/1000 for x in p)),all_extremes_granted=ok);assert ok==('guarded' in tag)
assert upper5(3519,-1)+upper5(3561,-1)>7000 and upper5(3710,-1)+upper5(850,-1)>4500
r=json.load(open(W/'path.15.json'))['case'];rc=lambda n:r[n]['copper_mohm']*.001;relay={};
for mode,i,path in [('NC_run',7,'NC_idealdiode'),('NC_peak',8,'NC_idealdiode'),('NO_reverse',2.4,'NO_charge')]:
 rr=rc('feed_to_com')+rc(path);relay[mode]=dict(local_copper_mV=i*rr*1000,local_copper_W=i*i*rr,assumed_additional_contact_W=i*i*.010,initial_100mohm_extrapolation_W=i*i*.100)
# One capacitor energy balance, no credit for the pack or other servos consuming regeneration.
v0=12.25;Cmin=.000720;vc=math.sqrt(v0**2+2*.001/Cmin);remote=vc+.2*(.080+.01014+.11+.18)+.075;assert remote<12.6
brake=dict(fast_return_test_J=.001,fast_peak_A=.2,Cmin_F=Cmin,remote_upper_V=remote,slow_return_A=.025,slow_return_J_max=.30,bleed_equilibrium_V=.025*333.3,zero_regen_to_1V_s=333.3*.0013*math.log(12.6),single_open_bleed_0p30J_cap_only_V=math.sqrt(v0**2+.60/Cmin),C911_12p6_max_J=.5*.0012*12.6**2,example_two_wheels_kg_speed_J=.5*3*.2**2,separate_sink_or_mechanical_required=True)
print(json.dumps(dict(board=B,thresholds=analog,timing=time,profiles=profiles,power=d,ports=port,K301=relay,braking=brake,qualification=False),indent=1,allow_nan=False))
