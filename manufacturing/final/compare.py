#!/usr/bin/env python3
"""Conditional cost comparisons only. All inputs local; one design, no coupons, USD, no ordering."""
import argparse,csv,collections,json
from decimal import Decimal as D
from pathlib import Path
H=Path(__file__).resolve().parent

def read(p):
    with p.open() as f:return list(csv.DictReader(f))

def unit(price,qty):
    for tier in price.split(','):
        if not tier:continue
        interval,val=tier.split(':');a,b=interval.split('-');
        if int(a)<=qty and (not b or qty<=int(b)):return D(val)
    return None

def compare(data,lot=5):
    if not 2<=lot<=29:raise ValueError('fixture tier example restricted to lots 2..29')
    rows=[r for r in read(data/'bom-per-ref.csv') if r['population']=='fit']; cat={r['LCSC Part']:r for r in read(H/'catalog.csv')};counts=collections.Counter(r['lcsc'] for r in rows);where=collections.defaultdict(list)
    for r in rows:where[r['lcsc']].append(r['ref'])
    smt={r['lcsc'] for r in rows if r['place_method'] in ('SMT','SMT+shell PTH')};smt_ext={c for c in smt if cat.get(c,{}).get('Library Type')=='Extended'};total=D(0);absent=[];short=[];priced_instock=D(0)
    for c,n in counts.items():
        qty=lot*n; item=cat.get(c,{});u=unit(item.get('Price',''),qty);avail=int(item.get('Stock',0) or 0)>=qty
        if not avail:short.append(' '.join(where[c]))
        if u is None:absent.append(' '.join(where[c]));continue
        total+=u*qty
        if avail:priced_instock+=u*qty
    calc=dict(lot=lot,per_assembly_placed=len(rows),distinct_catalog_ids=len(counts),candidate_SMT_feeders=len(smt),candidate_SMT_extended_feeders=len(smt_ext),catalog_material_priced_lines_USD=str(total),catalog_material_priced_and_sufficient_snapshot_stock_USD=str(priced_instock),groups_missing_any_applicable_price=absent,groups_short_snapshot_supply=short,standard_double_setup_stencil_USD='67.54',standard_fixture_2_if_required_USD='16.42',standard_feeders_if_all_individually_charged_USD=str(D('1.53')*len(smt)),economic_setup_stencil_USD_not_eligible='9.71',economic_feeders_if_all_extended_charged_USD_not_eligible=str(D('3.07')*len(smt_ext)),quote='NONE: partial materials and conditional published fee components only, not payable total')
    (data/'cost-screen.json').write_text(json.dumps(calc,indent=2)+'\n');return calc
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--data',type=Path,default=H/'data');a.add_argument('--lot',type=int,default=5);p=a.parse_args();print(json.dumps(compare(p.data,p.lot),indent=2))
