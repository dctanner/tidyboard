"""Verify every coarse/fine case, emit a compact decision receipt (never geometry)."""
from pathlib import Path
import itertools as it,json,sys
from loads import MODES
W=Path(sys.argv[1]); R={}; nr=lambda v:round(v,7)
for area in ('.12','.30'):
 obj=json.load(open(W/('rows'+area+'.json')));rs=obj['rows'];assert len(rs)==len(MODES)*108 and obj['baseline_delta_V']<2e-6
 assert {(r['mode'],r['kind'],*r['flips'],r['cc'],r['contact']) for r in rs}==set(it.product(MODES,('host','run','pulse'),range(2),range(2),(.20,.211,.25),('both','42-open','43-open')))
 legal=[r for r in rs if r['mode'] not in ('challenge','control') and r['cc']!=.25];modes={}
 for m in MODES:
  ss=[r for r in rs if r['mode']==m and r['cc']!=.25];r=ss[0];assert len(ss)==72
  bounds=lambda name,k,op:nr(op(q['box'][name][k] for q in ss))
  pl={k:bounds('padlo',k,min) for k in r['pads']};ph={k:bounds('padhi',k,max) for k in pl}
  if m not in ('challenge','control'):
   assert pl['LDO_IN']>3.0 and min(v for k,v in pl.items() if k.startswith('amp'))>2.90
   assert pl['mic']>2.3 and ph['mic']<2.7 and pl['U22']>=3.0 and ph['U22']<=3.6
   assert all(pl[k]>3.0 for k in ('J105g5','J105g9','J103','VREF_land')) and r['total']<=.300 and r['reflected']<=.45
  if m=='challenge':assert r['total']<.30 and pl['LDO_IN']<3.,'excessive local load must miss LDO screen despite OK total'
  modes[m]={'A_3V3':nr(r['total']),'A_5V_reflected_including_1V8':nr(r['reflected']),'local_min_V':pl,'local_max_V':ph}
 hosts={}
 for cc in (.20,.211,.25):
  ss=[r for r in rs if r['cc']==cc and r['mode'] not in ('challenge','control')];klist=ss[0]['hostlo'];low={k:nr(min(q['box']['hostlo'][k] for q in ss)) for k in klist};high={k:nr(max(q['box']['hosthi'][k] for q in ss)) for k in klist};assert (min(low.values())>=4.75)==(cc!=.25) and max(high[k] for k in ('cm5','j530','j611'))<=5.25 and max(high.values())<=5.50
  dev={k:[nr(min(q['box']['host_device'][k][0] for q in ss)),nr(max(q['box']['host_device'][k][1] for q in ss))] for k in ss[0]['box']['host_device']};assert all(4.50<v[0]<v[1]<5.50 for v in dev.values())
  hosts[str(cc)]={'min_V':low,'max_V':high,'local_5V_devices':dev}
 ccmax=lambda pred,ss:max((v,k,q['mode'],q['contact']) for q in ss for k,v in q['box']['contact_abs_A'].items() if pred(k))
 sc=ccmax(lambda k:k.startswith('CM-:'),legal);assert sc[0]<=.300
 cns={label:ccmax(pred,ss) for label,pred,ss in [('3V3_both',lambda k:k.startswith('CM-:'),[q for q in legal if q['contact']=='both']),('3V3_open',lambda k:k.startswith('CM-:'),legal),('5V',lambda k:k.endswith('CM+'),legal),('GND',lambda k:k.endswith('CM-'),legal)]}
 worst={}
 for k in legal[0]['pads']:
  q=min(legal,key=lambda r:r['box']['padlo'][k]);local=k in ('mic','buffer');worst[k]={'min_V':nr(q['box']['padlo'][k]),'droop_mV_vs_regulator_min':nr(1000*((2.45 if local else 3.135)-q['box']['padlo'][k])),'separate_max_feed_return_mV':[nr(max(r['box']['worst_feed_return_mV'][k][i] for r in legal)) for i in (0,1)],'argmin':[q[x] for x in ('mode','kind','cc','flips','contact')]}
 gdiff={k:nr(max(r['box']['logic_ground_abs_mV'][k] for r in legal)) for k in legal[0]['box']['logic_ground_abs_mV']};assert max(gdiff.values())<50,'50mV idle PCB/ground allowance exhausted even before noise'
 R[area]={'mode':modes,'logic_ground_abs_mV':gdiff,'matched_host_service':hosts,'worst_pad_across_admitted':worst,'max_abs_contact_A':[dict(type=k,A=nr(v),contact=p,mode=m,source_state=s) for k,(v,p,m,s) in cns.items()],'mic_to_comparator_buffer_abs_GND_mV':[nr(max(r['box']['mic_relative_gnd_mV'][i] for r in legal)) for i in (0,1)],'sheet_nodes':obj['mesh_nodes'],'cases':len(rs),'max_KCL_A':float('%.2g'%max(r['kcl'] for r in rs)),'control_max_abs_error_vs_signed_mV':nr(1000*obj['baseline_delta_V'])}
a,b=R.values();d=max(abs(a['mode'][m][s][k]-b['mode'][m][s][k]) for m in MODES for s in ('local_min_V','local_max_V') for k in a['mode'][m][s]);h=max(abs(a['matched_host_service'][c][s][k]-b['matched_host_service'][c][s][k]) for c in a['matched_host_service'] for s in ('min_V','max_V') for k in a['matched_host_service'][c][s]);assert max(d,h)<.001
from native import H
print(json.dumps(dict(native=H,mesh_max_delta_local_mV=nr(1000*d),mesh_max_delta_host_mV=nr(1000*h),results=R),indent=1))
