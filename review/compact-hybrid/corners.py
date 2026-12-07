"""Convert native FEM incremental voltages to both independent reference + fitted-divider extrema, never adding full currents a second time. Ripple budgets are conditional, not measured transient limits."""
import csv,hashlib,json,sys
from pathlib import Path
D=Path(__file__).resolve().parents[2]/'hardware/compact-hybrid';raw,out=map(Path,sys.argv[1:]);d=json.loads(raw.read_bytes());H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert d['native_sha256']==H(D/'tidyboard.kicad_pcb');prices={r['ref']:r for r in csv.DictReader((D/'delta-parts.csv').open())};assert [prices['R'+str(i)]['value']for i in (500,501,508,509)]==['13.8k 0.05%','1.50k 0.05%','78.7k 0.1%','10.0k 0.1%']
def corners(r,v,a,b,t,fr):return [r*(1+sgn*fr)*(1+a*(1+sgn*t)/(b*(1-sgn*t)))+sgn*v for sgn in [-1,1]]
main=corners(.5,.011,13.8,1.5,.0005,.01);aux=corners(.6,.025,78.7,10,.001,.015);oldmain=[5.0666667*.99-.011,5.0666667*1.01+.011];oldaux=[5.322*.985-.025,5.322*1.015+.025];cases={}
for r in d['rows']:
 for idx,mk in enumerate(('lo','hi')):
  pp=r['contact_volts_'+mk];r['local_source_'+mk]+=main[idx]-oldmain[idx];
  for key in pp:pp[key]=round(pp[key]+(aux[idx]-oldaux[idx] if key=='cc611' else main[idx]-oldmain[idx]),7)
for cc in [.20,.211,.25]:
 rr=[r for r in d['rows'] if r['loaded'] and r['CM5_A']==2.95 and r['VCONN1_A']==cc];assert len(rr)==12
 cases[str(cc)]={'lo':{key:min(r['contact_volts_lo'][key]for r in rr) for key in rr[0]['contact_volts_lo']},'hi':{key:max(r['contact_volts_hi'][key]for r in rr)for key in rr[0]['contact_volts_hi']},'peak_CM5_positive_A':max(r['cm5_max_positive_A']for r in rr),'peak_VBUS_or_return_contact_A':max(r['plug_contact_max_A']for r in rr),'above_min_disconnect':cc>=.225,'required_main_A':max(r['rail_A']for r in rr),'peak_boost_out_A':max(r['boost_output_A']for r in rr),'local_source_peak_V':max(r['local_source_hi']for r in rr),'qualifier':'forced closed; trip possible' if cc>=.225 else 'closed switch below minimum disconnect; DC screen, not qualification'}
d.update(main_remote_range_V=main,aux_local_range_V=aux,operating=cases,idle_upper={k:max(r['contact_volts_hi'][k]for r in d['rows'] if not r['loaded'] and not r['CM5_A'] and r['mode']=='host') for k in d['rows'][0]['contact_volts_hi']},max_contact_over_all_scanned={k:max(r['contact_volts_hi'][k]for r in d['rows']) for k in d['rows'][0]['contact_volts_hi']});out.write_text(json.dumps(d,indent=1)+'\n')
