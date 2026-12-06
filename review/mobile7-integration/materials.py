"""Join actual fitted candidate and poses to frozen BOM + ECO choices; isolated carrier vs legacy same-snapshot costs (partial only)."""
from pathlib import Path
import csv,json,collections,hashlib,sys
from decimal import Decimal as N
import pcbnew as k
D=Path(__file__).resolve().parent;R=D.parents[1];H=R/'hardware';sys.path.insert(0,str(R/'manufacturing/final'));from compare import unit
read=lambda p:list(csv.DictReader(p.open()));ref=R/'review/harness-fuse/bom/bom-per-ref.csv';legacy={r['ref']:r for r in read(ref)};cat={r['LCSC Part']:r for r in read(R/'manufacturing/final/catalog.csv')};by_mpn={v['MFR.Part']:c for c,v in cat.items()};subs={r['ref']:r['MPN'] for r in read(H/'mobile-motor/CARRIER-BOM.csv') if r['fit']=='replace'};variant=sys.argv[1] if len(sys.argv)>1 else 'mobile7-candidate';assert variant in ('mobile7-candidate','mobile7-local');outdir=D if variant=='mobile7-candidate' else D/'local';outdir.mkdir(exist_ok=True);bp=H/variant/'tidyboard.kicad_pcb';b=k.LoadBoard(str(bp));rows=[]
for f in sorted(b.GetFootprints(),key=lambda x:x.GetReference()):
 r=f.GetReference();old=legacy.get(r);mp=subs.get(r) or (old['candidate_mpn'] if old else (f.GetFieldText('MPN') if f.HasField('MPN') else ''));pop=old['population'] if old else ('mechanical' if r in ['MODULE1','H1','H2','H3','H4'] or not mp else ('land' if r.startswith('TP') else 'fit'));part=mp if pop=='fit' else '';code=old['lcsc'] if old and r not in subs else by_mpn.get(part,'');group='legacy' if old and r not in subs else 'substitute' if r in subs else 'addition';rows.append(dict(ref=r,population=pop,change=group,value=f.GetValue(),MPN=part,source_catalog_id=code,footprint=f.GetFPIDAsString(),x_mm=f.GetX()/1e6,y_mm=f.GetY()/1e6,rotation_deg=f.GetOrientationDegrees(),side='B' if f.IsFlipped() else 'F'))
with (outdir/'carrier-bom-pos.csv').open('w') as out:
 w=csv.DictWriter(out,list(rows[0]),lineterminator='\n' if variant=='mobile7-local' else '\r\n');w.writeheader();w.writerows(rows)
# For unmatched new MPNs: broad, EXPLICIT low-volume estimating assumptions, not availability or quotes.
def allowance(r):
 ref=r['ref'];return (1,5) if ref=='R936' else (2,8) if ref=='U941' and variant=='mobile7-local' else (4,12) if ref in ('U940','U941') else (2,8) if ref in ('U942','U943','U944','U960','U961','U962','U963','R960','Y960') else (.4,2.5) if ref[0] in 'UYJ' else (.3,3) if 'C0G' in r['value'] else (.03,.4)
def calc(rows,lot=5):
 fit=[r for r in rows if r['population']=='fit'];g=collections.defaultdict(list);total=N(0);missing=[];covered=0
 for r in fit:g[r['MPN']].append(r)
 for m,rr in g.items():
  codes=set(r['source_catalog_id'] for r in rr)-{''};assert len(codes)<=1;code=next(iter(codes),'');price=unit(cat.get(code,{}).get('Price',''),len(rr)*lot)
  if price is None:missing.append([r['ref'] for r in rr]);continue
  total+=price*len(rr)*lot;covered+=len(rr)
 return dict(placements=len(fit),unique_MPN=len(g),priced_placements=covered,unpriced_groups=missing,partial_USD_5=str(total))
lrows=[dict(ref=r['ref'],population=r['population'],MPN=r['candidate_mpn'],source_catalog_id=r['lcsc']) for r in legacy.values()];add=[r for r in rows if r['change']=='addition' and r['population']=='fit'];price=dict(board_sha256=hashlib.sha256(bp.read_bytes()).hexdigest(),baseline=calc(lrows),candidate=calc(rows),additions=len(add),added_placement_allowance_USD_1=[round(sum(allowance(r)[i] for r in add),2) for i in (0,1)],assumption='Low-volume rough allowance, all additions incl those with historical prices; do NOT add directly to candidate partial. Excludes external protection, module, populated harness, seven branch devices, board, yield, labour, NRE, qualification, shipping/tax. No quote.')
(outdir/'cost.json').write_text(json.dumps(price,indent=1)+'\n');print(price['baseline']['placements'],price['candidate']['placements'],len(add),price['added_placement_allowance_USD_1'],price['baseline']['partial_USD_5'],price['candidate']['partial_USD_5'])
