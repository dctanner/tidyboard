"""Postprocess both meshes for credible PVT sensitivity: independent hot divider deviations, actual local + remote nodes, worst-series tapped sense copper & plated barrels, nonzero FB/GOSNS bias. Unspecified operating leakage/TCR remain explicit qualification ceilings, not assumed datasheet maxima."""
from pathlib import Path
import json,hashlib,csv,sys,math
import pcbnew as k
B,S=map(Path,sys.argv[1:3]);b=k.LoadBoard(str(B));H=hashlib.sha256(B.read_bytes()).hexdigest();rho=.01724*(1+.00393*80)/1000; # ohm mm for 100 C, deliberately hotter than 80 C power FE
rs={};terms={}
for n in ['SYS_SENSE_P','SYS_SENSE_N','SYS_FB','SS_BOOST_FB']:
 row=[]
 for t in b.GetTracks():
  if t.GetNetname()!=n:continue
  if isinstance(t,k.PCB_VIA):r=rho*1.60/(math.pi*(t.GetDrillValue()/1e6)*.018*.90)
  else:r=rho*(t.GetLength()/1e6)/((.035 if t.GetLayer() in (k.F_Cu,k.B_Cu) else .0152)*.90*t.GetWidth()/1e6)
  row.append(r)
 rs[n]=sum(row)+.10;terms[n]=dict(tracks_plus_vias=len(row),upper_series_ohm=rs[n],sum_copper_barrel_ohm=sum(row),assumed_spreading_and_pad_allowance_ohm=.10)
def bounds(v,rf,rt,rb,tol,thermal):return [v*(1+sg*rf)*(1+rt*(1+sg*tol)*(1+sg*thermal)/(rb*(1-sg*tol)*(1-sg*thermal))) for sg in [-1,1]]
# Use independent opposite-sign 25ppm/K x 100K for each resistor. Not a claim of thermal matching. Additionally report 50 ppm/K sensitivity.
summary={}
for den in ['.075','.15']:
 d=json.loads((S/('corner'+den+'.json')).read_bytes());assert d['native_sha256']==H;result={}
 for ppm in [25,50]:
  th=ppm*1e-6*100.;mr=bounds(.5,.01,13.8,1.5,.0005,th);ar=bounds(.6,.015,78.7,10,.001,th);lower=[x-.011 if i==0 else x+.011 for i,x in enumerate(mr)];aux=[x-.025 if i==0 else x+.025 for i,x in enumerate(ar)];cols=[]
  for r in d['rows']:
   v=r['feedback_node_deltas_V'];r47=47*(1-.01)*(1-.01);r0=.10;I=.505/(1500*(1-.0005)*(1-th));imaxp=I+.0000001+abs(v['pos_local_minus_remote'])/r47;imaxn=I+.000095+abs(v['neg_local_minus_remote'])/r47
   mp=imaxp*(rs['SYS_SENSE_P']+r0)+imaxn*(rs['SYS_SENSE_N']+r0)+.0000001*(13800*(1+.0005)*(1+th)+rs['SYS_FB'])
   # R508.1 and R509.2 are actual feedback rail/return nodes, not ideal output/ground. Add boost FB leakage x Rupper and small maximum interconnect drop.
   ab=abs(v['boost_out_minus_upper_R'])+abs(v['boost_GND_minus_lower_R'])+30e-9*78700*(1+.001)*(1+th)+.000065*rs['SS_BOOST_FB']
   # Incremental divider/remote default/Iq load allowance on the HOT solved supply and return (up to 4mA times qualified <=0.25 ohm extra common path).
   auxextra=.001;mainextra=.001;row={}
   for i,(s,sg) in enumerate([('lo',-1),('hi',1)]):
    pp=r['contact_volts_'+s];row[s]={key:(p+(aux[i]-d['aux_local_range_V'][i])+sg*(ab+auxextra) if key=='cc611' else p+(lower[i]-d['main_remote_range_V'][i])+sg*(mp+mainextra))for key,p in pp.items()}
   cols.append((r,row,abs(v['neg_pickup_minus_AGND'])+imaxn*(rs['SYS_SENSE_N']+r0),mp,ab))
  def cut(rr):return {'min':{n:min(e[1]['lo'][n]for e in rr)for n in rr[0][1]['lo']},'max':{n:max(e[1]['hi'][n]for e in rr)for n in rr[0][1]['hi']}}
  local_hi=max(e[0]['local_source_hi']+lower[1]-d['main_remote_range_V'][1]+e[3]+.001 for e in cols)
  result[ppm]=dict(max_local_main_at_converter_V=local_hi,remote_main_static_before_trace_and_ripple_V=mr,aux_static_before_trace_and_ripple_V=ar,qualified_common_mode_limit_V=.10,worst_abs_GOSNS_common_mode_V=max(e[2]for e in cols),max_feedback_path_bias_and_pickup_error_main_aux_V=[max(e[3] for e in cols),max(e[4]for e in cols)],loaded={str(cc):cut([e for e in cols if e[0]['loaded'] and e[0]['VCONN1_A']==cc and e[0]['CM5_A']==2.95]) for cc in (.2,.211,.25)},nominal_idle=cut([e for e in cols if not e[0]['loaded'] and e[0]['mode']=='host' and not e[0]['CM5_A']]),all_cases=cut(cols));
 summary[den]=result
print(json.dumps(dict(board_sha256=H,geometry=terms,assumed_delta_temperature_K=100,local_link_Rmax_ohm=.10,qualified_main_operating_FB_bias_A=1e-7,gosns_max_A=95e-6,boost_FB_A=30e-9,extra_hot_supply_and_return_error_V=.001,summary=summary,note='25 ppm/K and 50 ppm/K sensitivities; verify actual resistor suffix/PVT, operating bias and ripple/step budgets. Main 1nA is typical only (non-switching / EN=0), not used as its maximum. 250 mA at J611 forces on; below voltage floor at some stress corners and may disconnect at 225mA. No claim that nominal no-load equals maximum transient.'),indent=1))
