"""Eight-layer inspection gate: verify actual L1..8 X2 files, job material stack, native parameters and physical all-pin reconstruction from a new plot. Failing topology is recorded, never a fab approval."""
from pathlib import Path
import json,sys,hashlib,csv,collections
from cam_audit8 import main
from gerbonara import GerberFile
from sexpr import load,kids,kid,val
import pcbnew as k
from shapely.geometry import Polygon
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();D=Path(__file__).resolve().parent;E=('gtl','g1','g2','g3','g4','g5','g6','gbl')
def check(B,W):
 W=Path(W);B=Path(B);C=W/'films';S=json.loads((D/'stack.json').read_text()); b=k.LoadBoard(str(B));assert b.GetTitleBlock().GetComment(0)==S['name'];assert b.GetCopperLayerCount()==8 and b.GetDesignSettings().GetBoardThickness()==1600000; native=kid(kid(load(B),'setup'),'stackup'); layers=kids(native,'layer'); mats=[float(kid(l,'thickness')[1]) for l in layers if 'dielectric ' in l[1]];foils=[float(kid(l,'thickness')[1]) for l in layers if val(kid(l,'type')[1])=='copper'];assert (mats,foils)==(S['dielectric_mm'],S['copper_mm']);assert abs(sum(mats+foils)+.03048-1.6)<1e-7
 bb=b.GetBoardEdgesBoundingBox();poly=k.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(poly,False) and poly.OutlineCount()==1 and not poly.HoleCount(0);c=poly.Outline(0);outline=Polygon([(c.CPoint(i).x/1e6,c.CPoint(i).y/1e6) for i in range(c.PointCount())]);area=outline.area;x,y,X,Y=outline.bounds;rect=(X-x)*(Y-y);assert area<=7120.967 and rect<=7125
 job=json.loads(next(C.glob('*.gbrjob')).read_text());cs=[q for q in job['FilesAttributes'] if q['FileFunction'].startswith('Copper,')];assert len(cs)==8; rows=[];th=[q['Thickness'] for q in job['MaterialStackup'] if q['Type']=='Copper'];assert th==foils;ds=[q['Thickness'] for q in job['MaterialStackup'] if q['Type']=='Dielectric'];assert len(ds)==7 and all(abs(a-b)<=.00005 for a,b in zip(ds,mats));
 for i,(f,e) in enumerate(zip(cs,E),1):
  p=C/f['Path'];func=f'Copper,L{i},'+('Top' if i==1 else 'Bot' if i==8 else 'Inr');assert f['FileFunction']==func and p.suffix=='.'+e and f'TF.FileFunction,{func}' in p.read_text();g=GerberFile.open(p);assert len(g.objects)>0;nonpad=sum(type(x).__name__ not in ('Flash',) for x in g.objects);assert nonpad>0,(i,'only flashed pads: no routed copper/plane');rows.append({'function':func,'sha256':sha(p),'artwork_objects':len(g.objects),'non_flash':nonpad});
 return {'source_sha256':sha(B),'stack_id':S['name'],'stack_spec_sha256':sha(D/'stack.json'),'area_mm2':area,'box_mm2':rect,'layers':rows,'files':{p.name:sha(p) for p in sorted(C.iterdir())},'inspection_only':True}
if __name__=='__main__':
 B,W=map(Path,sys.argv[1:3]);gate=check(B,W);C=W/'films';pin=Path('hardware/tidyboard/checks/all-pins.csv');part=W/'partitions.json';
 try:main(C,pin,part,copper_images=E)
 except AssertionError as err:
  if str(err)!='Plotted artwork connectivity screen failed':raise
 results=json.loads(part.read_text()); comps=results['components'];c=collections.Counter(n for g in comps for n in g['labels']);shorts=[g['labels'] for g in comps if len(g['labels'])>1];opens={n:k for n,k in sorted(c.items()) if k>1};pins={tuple(p) for g in comps for p in g['pins']};assert len(pins)==1056 and len(c)==322;gate.update(pin_identities=len(pins),named_nets=len(c),physical_named_islands=len(comps),all_single_pure=not shorts and not opens,open_nets=opens,shorts=shorts);(W/'cam.json').write_text(json.dumps(gate,indent=1)+'\n'); print('eight films, actual Excellon union:',len(opens),'split nets;',len(shorts),'shorts.');sys.exit(not gate['all_single_pure'])
