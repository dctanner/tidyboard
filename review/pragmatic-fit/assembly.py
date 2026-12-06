"""Quantify incremental positions/courtyards, cost and CM5 fit directly on native. Assembly is a separate hold."""
from pathlib import Path
import sys,json,hashlib,csv,math
import pcbnew as k
from shapely.geometry import Polygon
R=Path(__file__).resolve().parents[2];D=R/'review/pragmatic-fit';H=R/'hardware/pragmatic-fit';sha=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest();inp=Path(sys.argv[1]);assert sha(inp)=='345cff9ebe01c9bf778234ca0ff8c0e0393abf292c1c7974a1dbd810b9327cd8';sys.path.insert(0,str(R/'hardware/tidyboard/tools'));from fit_paths import screen
B=H/'tidyboard.kicad_pcb';a,b=[k.LoadBoard(str(p)) for p in (R/'hardware/size25-six/tidyboard.kicad_pcb',B)];fp=lambda q:{f.GetReference():f for f in q.GetFootprints()};aa,bb=fp(a),fp(b);added=sorted(bb.keys()-aa.keys());assert len(added)==35 and aa.keys()-bb.keys()=={'TP510','TP902'};fit=screen(b,json.loads(inp.read_bytes()));assert not fit['objections'];vec=lambda p:tuple(i/1e6 for i in p)
for key in aa.keys() & bb.keys():
 f,g=aa[key],bb[key];assert f.GetPosition()==g.GetPosition() and abs(f.GetOrientationDegrees()-g.GetOrientationDegrees())<1e-5 and f.IsFlipped()==g.IsFlipped() and f.GetFPIDAsString()==g.GetFPIDAsString(),key
cy={}
for r,f in bb.items():
 s=f.GetCourtyard(f.GetLayer());
 if s.OutlineCount():cy[r]=Polygon([vec(p) for p in s.COutline(0).CPoints()]).buffer(0)
rows=list(csv.DictReader((H/'population.csv').open()));fitted={r['ref'] for r in rows if r['population']=='fit'};assert len(fitted)==281 and set(added)<=fitted
gaps={};body=bb['MODULE1'].GetBoundingBox(False,False);from shapely.geometry import box
cm=box(*vec(body.GetOrigin()),*vec(body.GetEnd()));boot=[(r,Polygon(z['polygon'])) for r,z in fit['paths'].items() if 'polygon'in z]
for r in added:
 f=bb[r];s=cy[r];d,other=min((s.distance(g),t) for t,g in cy.items() if t!=r and bb[t].IsFlipped()==f.IsFlipped() and (t in fitted or t in ('H1','H2','H3','H4','MODULE1')));plug,pname=min((s.distance(g),t)for t,g in boot);gaps[r]=dict(nearest_yard_mm=d,neighbor=other,nearest_xy_plug_mm=plug,plug=pname,CM5_rect_xy_mm=s.distance(cm) if f.IsFlipped() else None);assert d>.009 and plug>0 and (not f.IsFlipped() or s.distance(cm)>.20),(r,gaps[r]);
 # Via-in-land process receipts identify actual physical bores in the added component-side pad polygons, not an assumption about their drill layer.
vias=[t for t in b.GetTracks()if isinstance(t,k.PCB_VIA)];pofv={}
for r in added+['Q900']:
 f=bb[r];hits=[]
 for p in f.Pads():
  for v in vias:
   if v.GetNetname()==p.GetNetname() and p.HitTest(v.GetPosition()):hits.append([p.GetNumber(),*vec(v.GetPosition()),v.GetDrillValue()/1e6])
 if hits:pofv[r]=hits
# Planning allowances for five-board demand, NOT prices/quote. Keep quantity bases separate. Increment 2 bare TP removals save zero placements. Unpriced passives explicit, C908 replaced cost-neutral, all keyed to actual BOM.
prices={};host={'U635','R635','R636','R637',*[f'C{i}'for i in range(635,642)]}
for r in added:
 if r in host:band=(15.818,15.818) if r=='U635' else (2,7) if r in ('C639','C640') else (.125,.5625)
 else:band=(2.5,7) if r in ('U930','U934') else (1,3.5) if r in ('R930','R934') else (.7,2.5) if r=='U935' else (.15,.9) if r in ('U931','U932') else (.06,.40) if r.startswith('D') else (.04,.60) if r=='C935' else (.02,.20)
 prices[r]=band
base=[111.13,191.87];delta=[round(sum(x[i]for x in prices.values()),2)for i in (0,1)];out={'board_sha256':sha(B),'base_sha256':sha(R/'hardware/size25-six/tidyboard.kicad_pcb'),'population_sha256':sha(H/'population.csv'),'cm5_bounds_sha256':sha(inp),'added':added,'retained_pose_count':len(aa.keys()&bb.keys()),'fitted':[246,281],'removed_bare_lands':['TP510','TP902'],'added_yards':gaps,'POFV_center_in_lands_mm':pofv,'fit':fit,'USD_parts_only_qty5_assumptions':prices,'USD_base':base,'USD_delta':delta,'USD_new':[round(x+y,2)for x,y in zip(base,delta)]};print(json.dumps(out,indent=1))
