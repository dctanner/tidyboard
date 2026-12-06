"""Forensics after strict gate rejects a board. Counts ALL islands and anomalies without early exit. CANNOT pass an assembly, replace gate.sh, issue a gate.json or authorize plotting/ordering. Nonzero exit on ANY discrepancy. No connectivity via net-name labels."""
from pathlib import Path
import sys,json,csv,collections,hashlib
HERE=Path(__file__).resolve().parent;R=HERE.parents[1];sys.path[:0]=[str(R/'manufacturing/size25'),str(R/'manufacturing/argo-process')]
from cam_audit import shape,read_x2,classify,ExcellonFile,MM,union_all,get_parts,STRtree
from fabstack import native,files,sha

def report(B,W):
 cam=W/'films';reg=json.loads((W/'register.json').read_text());assert reg['board_sha256']==sha(B) and native(B)['name']=='JLC08161H-3313';E=files(cam,8);assert reg['films_sha256']=={p.name:sha(p) for p in cam.iterdir()};bind={(r['assembled_ref'],r['pad']):r['assembled_pcb_net'] for r in csv.DictReader((R/'hardware/tidyboard/checks/all-pins.csv').open())};assert len(bind)==1056;ps=collections.defaultdict(set);parents={};nobj=0;fracture=[];active=collections.defaultdict(lambda:collections.defaultdict(set));dr=[];non_pure=[]
 for typ in ('PTH','NPTH'):dr.append([shape(p) for o in ExcellonFile.open(next(cam.glob('*-'+typ+'.drl'))).objects for p in o.to_primitives(MM)])
 holes=union_all(sum(dr,[]));barrels=[[] for _ in dr[0]]
 for l in E:
  copper=[];pins=[];labels=[]
  for o,attrs in read_x2(next(cam.glob('*.'+l))):
   p=[shape(s) for s in o.to_primitives(MM)];copper+=p;n=(attrs.get('.N') or ('',))[0].replace('\\002C',',')
   if attrs.get('.P') and attrs['.P'][1]:
    key=tuple(attrs['.P'][:2]);assert key in bind and n in ('','N/C',bind[key]);pins.append((key,union_all(p)))
   if n not in ('','N/C') and (type(o).__name__=='Region' or classify(o)=='track'):labels.append((n,union_all(p)))
  parts=[p for p in get_parts(union_all(copper).difference(holes)) if p.area>1e-9];tree=STRtree(parts)
  def hit(p,tol):return [int(i)+nobj for i in tree.query(p,predicate='intersects') if parts[i].intersection(p).area>tol]
  for i,h in enumerate(dr[0]):barrels[i]+=hit(h.boundary.buffer(.0005),1e-7)
  for key,p in pins:
   ids=hit(p,1e-6);ps[key].update(ids)
   if len(ids)!=1:fracture.append([l,*key,ids]);
  for n,p in labels:active[l][n].update(hit(p,1e-7))
  nobj+=len(parts)
 def root(i):
  while i in parents:i=parents[i]
  return i
 for ids in barrels:
  for j in ids[1:]:
   a,b=root(ids[0]),root(j)
   if a!=b:parents[b]=a
 nparts=collections.defaultdict(set);labels=collections.defaultdict(set);groups=collections.defaultdict(list)
 for p,nn in bind.items():
  for i in {root(j) for j in ps[p]}:nparts[nn].add(i);labels[i].add(nn);groups[i].append(list(p))
 for l,grp in active.items():
  for n,ids in grp.items():
   bad={root(j) for j in ids if labels.get(root(j))!={n}}
   if bad:non_pure.append([l,n,len(bad)])
 opens={n:len(ids) for n,ids in nparts.items() if len(ids)!=1};shorts={i:sorted(v) for i,v in labels.items() if len(v)!=1};return dict(board_sha256=sha(B),stack=native(B)['name'],file_hashes=reg['films_sha256'],PTH=len(dr[0]),NPTH=len(dr[1]),all_layers=E,named_pin_identities_seen=sum(bool(ps[p]) for p in bind),named_nets_seen=len(nparts),geometric_pin_islands=len(groups),pure_pin_islands=sum(len(v)==1 for v in labels.values()),split_named_nets=opens,shorted_islands=shorts,ambiguous_or_drill_split_X2_flashes=fracture,orphan_or_nonpure_routed_labels=non_pure,insufficient_barrel_contacts=sum(len(ids)<2 for ids in barrels),unnamed_islands=len({root(i) for i in range(nobj)}-set(groups)),components=[{'pins':p,'nets':sorted(labels[i])} for i,p in sorted(groups.items())],pass_authority=False)
if __name__=='__main__':
 B,W,O=map(Path,sys.argv[1:4]);a=report(B,W);O.write_text(json.dumps(a,indent=1)+'\n');print('FORENSICS ONLY',a['named_pin_identities_seen'],a['geometric_pin_islands'],len(a['split_named_nets']),len(a['shorted_islands']));sys.exit(2 if a['split_named_nets'] or a['shorted_islands'] or a['ambiguous_or_drill_split_X2_flashes'] or a['insufficient_barrel_contacts'] or a['orphan_or_nonpure_routed_labels'] or a['named_pin_identities_seen']!=1056 or a['named_nets_seen']!=322 else 0)
