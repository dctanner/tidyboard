"""Cost/size and paired-copper comparison; no schematic or copper changes, no release path."""
from pathlib import Path
import csv,json,gzip,collections,hashlib
D=Path(__file__).resolve().parent;E=D/'evidence';R=D.parents[1]
def js(p):return json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
def rows(p):return list(csv.DictReader(p.open()))
bom={r['ref']:r for r in rows(D/'carrier-bom-pos.csv')};cost=js(D/'cost.json');legacy={r['ref']:r for r in rows(R/'review/harness-fuse/bom/bom-per-ref.csv')}
# Assumed low/high USD per unquoted line, no double-counting historical priced parts.
def estimate(r):
 if r=='U500':return 12,45
 if r in ('U940','U941'):return 4,12
 if r in ('U942','U943','U960','U961','U962','U963','R960','Y960'):return 2,8
 if r in ('C500','C905'):return 1,8
 if r.startswith('J'):return .4,5
 if r[0] in 'UY':return .4,2.5
 if r in ('C501','C511','C512','C523','C524','C525','C908','C960','C961','C962','C963','C972','R510'):return .30,3
 return .03,.40
allcost={}
for mode in ('baseline','candidate'):
 c=cost[mode];missing=sum(c['unpriced_groups'],[]);assert c['placements']-c['priced_placements']==len(missing);tot=float(c['partial_USD_5'])/5
 allcost[mode]=dict(known=tot,unpriced=len(missing),estimated_all_fitted_USD_1=[round(tot+sum(estimate(r)[j] for r in missing),2) for j in (0,1)])
# Architecture group count (units not quoted); two safety channels + timing are NOT replaced by host software.
# Each tuple lists number, USD per part lower/upper ad hoc lot-5 planning allowance.
groups={
 'RUN shunt, INA302A3, two LIMIT resistors, delay C, bypass':[(1,1,5),(1,2,9),(2,.03,.4),(1,.3,3),(1,.03,.4)],
 'high impedance pack warning network to spare U902.13, hysteresis':[(3,.03,.4)],
 'whole 5V: 4-terminal low-R element, INA296A5, bypass':[(1,1,5),(1,2,8),(1,.03,.4)],
 'signed motor: R960, INA303A2, low-Z midref buffer, bypass/REF network, low limit and small delay resistor':[(1,2,8),(1,2,9),(1,.5,3),(5,.03,.4)],
 'motor positive LIMIT1 selected resistances, TMUX, bypass and fail-default pulls':[(4,.03,.4),(1,.4,2.5),(3,.03,.4)],
 'one local policy MCU incl >=12-bit ADC, reference + caps, clock, reset, sensor fail-highs':[(1,2,8),(1,2,8),(1,.4,2.5),(6,.03,.4)],
 'locked hardware eligibility sequencer, Y960, supply caps, separate external analog peak watchdog/comparator plus edge/rearm components':[(1,1,6),(1,2,8),(1,.4,2.5),(1,.3,3),(6,.03,.4)],
 'independent motor DFF + AND, POR, decouplers, pulls, clear steering + open-drain veto and main/PARK drivers':[(3,.4,2.5),(5,.03,.4),(4,.03,.4),(3,.03,.4)],
 'dry proof and input protection/diagnostics allowance':[(1,.4,3),(2,.03,.4)]}
plan={k:{'qty':sum(x[0] for x in v),'USD': [round(sum(x[0]*x[j] for x in v),2) for j in (1,2)]} for k,v in groups.items()};n=sum(x['qty'] for x in plan.values());s=[round(sum(x['USD'][i] for x in plan.values()),2) for i in (0,1)]
keys=['J530_V','J611_V','VCONN0_V','VCONN1_V','CM5_V'];pair={}
for mesh in ('.15','.075'):
 a=js(E/('uncut'+mesh+'.json.gz'));b=js(E/('ports'+mesh+'.json.gz'));assert a['board_sha256']=='fc8a07c546285d876cad1a3d0f1eba0ed5c3009cfdfbfa03d3549a4eac1c081a' and b['board_sha256']==cost['board_sha256'] and len(a['rows'])==len(b['rows'])==48
 assert [(r['mode'],r['phase'],r['orient']) for r in a['rows']]==[(r['mode'],r['phase'],r['orient']) for r in b['rows']];assert max(r['KCL_max_residual_A'] for r in a['rows'])<2e-5
 pair[mesh]={}
 for mode in sorted({r['mode'] for r in a['rows']}):
  group={name:{k:min(r[k] for r in j['rows'] if r['mode']==mode) for k in keys} for name,j in [('uncut',a),('integrated',b)]};group['lost_mV']={k:1000*(group['uncut'][k]-group['integrated'][k]) for k in keys};pair[mesh][mode]=group
for mode,current in [('usb7',7),('full8.5',8.5)]:
 v=pair['.075'][mode]['uncut'];pair['.075'][mode]['mated_VBUS_additional_common_path_budget_mohm']=(min(v['J530_V'],v['J611_V'])-4.75)*1000/current
star=rows(R/'hardware/mobile-motor/star/BOM.csv');assert len(star)==15 and sum(r['ref'].startswith('F') for r in star)==7
out=dict(native_additions_by_ref=dict(collections.Counter(r['ref'][0] for r in bom.values() if r['change']=='addition' and r['population']=='fit')),native_cost_all_fitted_planning=allcost,paired_minimum_across_12_same_load_and_return_cases=pair,shared_architecture_unrouted=dict(groups=plan,total_extra=n,total_fit=246+n,extra_cost_USD=s,planning_only_total_USD=[round(allcost['baseline']['estimated_all_fitted_USD_1'][i]+s[i],2) for i in (0,1)]),external_passive_star=dict(laminate_mm2=82*40,board_placements=len(star),separate_inserts=7))
(D/'shared-trade.json').write_text(json.dumps(out,indent=1)+'\n');print(allcost,n,s,out['shared_architecture_unrouted']['planning_only_total_USD']);print([(k,round(v.get('mated_VBUS_additional_common_path_budget_mohm',0),4)) for k,v in pair['.075'].items()]);
