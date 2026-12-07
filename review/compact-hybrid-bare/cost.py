"""Read-only local dated catalog. No fetch/order. Lot five, group shared codes and price exact suffix; not a landed quote."""
import csv,json,sqlite3,sys,collections
from pathlib import Path
bom,db,out=map(Path,sys.argv[1:]);rd=lambda p:list(csv.DictReader(p.open()));src=sqlite3.connect('file:'+str(db)+'?mode=ro',uri=True);groups=collections.defaultdict(list);matched={};new={r['ref']for r in rd(Path('hardware/compact-first-bay/bias-parts.csv'))}
for r in rd(bom):
 if r['population']!='fit':continue
 mp=r['candidate_mpn'];code=r['lcsc'];rows=src.execute('select "MFR.Part", "LCSC Part", Package,Description, Price,Stock from parts where "MFR.Part" match ? and lower("MFR.Part")=lower(?)',('"'+mp.replace('"','""')+'"',mp)).fetchall();rows=[x for x in rows if not code or x[1]==code];key=code or mp;groups[key].append(r['ref']);
 if r['ref']in new:assert len(rows)==1 and (r['ref']=='U508' or rows[0][2]in r['footprint']),(r,rows)
 if rows:matched[key]=rows[0]
prices=[];missing=[];short=[];delta={};total=adequate=add=0
for key,refs in sorted(groups.items()):
 need=5*len(refs);v=matched.get(key);cost=None
 if v and v[4]:
  tiers=[(int(t.split('-')[0]),float(t.split(':')[-1]))for t in v[4].split(',')];avail=[p for q,p in tiers if q<=need];cost=round(need*avail[-1],4) if avail else None
 if v and v[5] and int(v[5])<need:short.append(key)
 if cost is None:missing.append(key)
 else:
  total+=cost
  if v and v[5]and int(v[5])>=need:adequate+=cost
 if any(r in new for r in refs):
  delta[key]=dict(refs=refs,mpn=v[0],code=v[1],package=v[2],description=v[3],price_tiers=v[4],stock=v[5],lot5_cost=cost);add+=(cost or 0)*len([r for r in refs if r in new])/len(refs)
Path(out).write_text(json.dumps(dict(snapshot=src.execute('select date from meta').fetchone()[0],quantity=5,currency='USD; unquoted partial materials only',fitted_lot5_partial=round(total,4),sufficient_stock_priced_only=round(adequate,4),groups=len(groups),unpriced=missing,below_qty=short,added_lot5_partial=round(add,4),delta=delta),indent=2)+'\n')
