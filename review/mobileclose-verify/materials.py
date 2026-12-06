"""Complete carrier delta and grouped population. No inference of stock, alternate equivalence, or actual-component qualification from part-number spellings."""
from pathlib import Path
import csv,json,collections,sys
D=Path(__file__).resolve().parent;R=D.parents[1];H=Path(sys.argv[1]) if len(sys.argv)>1 else R/'hardware/mobileclose-verify';read=lambda p:list(csv.DictReader(open(p)));pop=read(H/'population.csv');fit=[x for x in pop if x['population']=='fit'];assert len(fit)==312 and len({x['ref']for x in pop})==len(pop)
with open(H/'delta-bom.csv','w') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow(['reference','value','MPN','footprint']);w.writerows([x['ref'],x['native_value'],x['candidate_mpn'],x['footprint']] for x in pop if x['change']!='retained')
with open(H/'grouped-fit.csv','w') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow(['candidate_MPN','footprint','count','references']);m=collections.defaultdict(list)
 for x in fit:m[x['candidate_mpn'],x['footprint']].append(x['ref'])
 for (mpn,fp),refs in sorted(m.items()):w.writerow([mpn,fp,len(refs),' '.join(sorted(refs))]);assert mpn
# Relative planning only vs same-functionality donor arithmetic; conservative allowances at FIVE boards, not panel/assembly/system savings.
a={r['ref']:r for r in read(R/'hardware/pragmatic-fit/population.csv') if r['population']=='fit'};diff=[x for x in fit if x['ref']not in a];changed=[x['ref']for x in fit if x['ref']in a and x['candidate_mpn']!=a[x['ref']]['candidate_mpn']];assert len(diff)==31
rates={'U970':(4,10),'U971':(4,10),'R970':(1,3.5),'R971':(1,3.5),'U940':(2,6),'Y940':(.3,1.5),'J940':(.35,1.5),'U941':(.35,1.6),'Q940':(.04,.35),'Q941':(.04,.35)};items={x['ref']:rates.get(x['ref'],(.025,.35)) for x in diff};tot=[round(sum(v[i] for v in items.values()),2)for i in (0,1)];(D/'evidence/economy.json').write_text(json.dumps(dict(basis='engineering USD per-board allowances, five-board demand, not current quotes; changed passive SKUs not priced as savings',native_fitted=312,donor_fitted=len(a),unchanged_sites_reselected=changed,incremental_allowance_by_ref=items,incremental_low_high_USD=tot,excluded=['PCB/panel area and POFV','assembly and calibration/test yield','PCB hot screening','pack fusing/enclosure','loom, brakes, integration and actuators']),indent=1)+'\n')
