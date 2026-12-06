"""Same courtyard ∪ fitted STEP box site convention both sides of the ECO; keep occupied new area outside old sites in net budget. No GND pour or thermal relief cutback credited."""
from pathlib import Path
import pcbnew as k,sys,json,math,hashlib,importlib.util
from shapely import box,Polygon,Point,LineString,union_all,prepare
root=Path(__file__).resolve().parents[2];spec=importlib.util.spec_from_file_location('budget',root/'review/space-budget/area.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);C=Path(sys.argv[1]);before=root/'hardware/size25-six/tidyboard.kicad_pcb';after=C/'trial/hardware/size25-six/tidyboard.kicad_pcb';base=json.loads((root/'review/harness-fuse/proof/solid-fit.json').read_text())['occurrence_boxes_xyz_y_up_mm'];bb=dict(base);bb['K301']=json.loads((C/'assembly.json').read_text())['relay_bbox_xyz_y_up_mm'];b0,b1=[k.LoadBoard(str(p)) for p in (before,after)];refs=['K301','R301','D301']
def site(b,r,br):
 f=b.FindFootprintByReference(r); lo,hi=br[r];return mod.shape(f.GetCourtyard(k.F_CrtYd)).union(box(lo[0],-hi[1],hi[0],-lo[1])).intersection(mod.outline(b))
a,z=[{r:site(b,r,o) for r in refs} for b,o in [(b0,base),(b1,bb)]];before_u,after_u=map(lambda x:union_all(list(x.values())),(a,z));retired=before_u.difference(after_u);roi=box(*retired.bounds).buffer(1);layers=list(b1.GetEnabledLayers().CuStack());tracks={l:[] for l in layers};zones={l:[] for l in layers};cour=[];fpf=[]
for f in b1.GetFootprints():
 cr=mod.shape(f.GetCourtyard(k.F_CrtYd));
 if f.GetReference() not in refs:cour.append(cr)
 for p in f.Pads():
  for l in layers:
   if p.IsOnLayer(l):
    g=mod.shape(p.GetEffectivePolygon(l));
    if g.intersects(roi):tracks[l].append(g)
for t in b1.GetTracks():
 xy=lambda pt:tuple(v/1e6 for v in pt);p,q=xy(t.GetStart()),xy(t.GetEnd());
 if not (LineString([p,q]) if p!=q else Point(p)).intersects(roi.buffer(3)):continue
 for l in layers:
  if t.IsOnLayer(l):
   ps=k.SHAPE_POLY_SET();t.TransformShapeToPolygon(ps,l,0,1000,k.ERROR_OUTSIDE);tracks[l].append(mod.shape(ps))
for zone in b1.Zones():
 for l in layers:
  if zone.IsOnLayer(l) and zone.HasFilledPolysForLayer(l):zones[l].append(mod.shape(zone.GetFilledPolysList(l)).intersection(roi))
un=lambda seq:union_all(seq);buffer=.25;gap=retired.difference(un(cour).buffer(buffer));top=gap.difference(un(tracks[k.F_Cu]+zones[k.F_Cu]).buffer(buffer));metal=[g for l in layers for g in tracks[l]];allx=gap.difference(un(metal).buffer(buffer));allfilled=allx.difference(un([g for l in layers for g in zones[l]]).buffer(buffer));
def maxrect(g):
 # Guaranteed covered rectangles only; enumerates 0.25 mm native grid CELLS, not samples at centres.
 lo,ly,hi,hy=retired.bounds;step=.25;xs=[i*step for i in range(math.floor(lo/step),math.ceil(hi/step)+1)];ys=[i*step for i in range(math.floor(ly/step),math.ceil(hy/step)+1)]; heights=[0]*(len(xs)-1);best=(0,None);prepare(g)
 for y in ys[:-1]:
  for i,x in enumerate(xs[:-1]):heights[i]=heights[i]+1 if g.covers(box(x,y,x+step,y+step)) else 0
  for i,h in enumerate(heights):
   if h==0:continue
   j=i;k=i+1
   while j>0 and heights[j-1]>=h:j-=1
   while k<len(heights) and heights[k]>=h:k+=1
   ar=(k-j)*h*step**2
   if ar>best[0]:best=ar,[xs[j],y+step-h*step,xs[k],y+step]
 return dict(area_mm2=best[0],bounds_mm=best[1])
outline=mod.outline(b1);out={'before_by_ref_mm2':{r:v.area for r,v in a.items()},'after_by_ref_mm2':{r:v.area for r,v in z.items()},'before_union_mm2':before_u.area,'after_union_mm2':after_u.area,'net_site_reduction_mm2':before_u.area-after_u.area,'old_only_mm2':retired.area,'new_only_mm2':after_u.difference(before_u).area,'outline_mm2':outline.area,'outline_delta_mm2':outline.area-mod.outline(b0).area,'clearance_mm':buffer,'old_only_top_with_actual_fill_clear_mm2':top.area,'old_only_top_rect':maxrect(top),'old_only_all_explicit_tracks_pads_vias_mm2_remaining':allx.area,'all_explicit_rect':maxrect(allx),'old_only_all_six_layers_including_fills_mm2_remaining':allfilled.area,'all_incl_fill_rect':maxrect(allfilled),'interpretation':'Top-only is no-drill geometric screen; heat spread, service, undersides and mating excluded; all-six with existing fills and .25 mm halo is board-preserving through-clear pocket. Not board shrink.'};print(json.dumps(out,indent=2));
# Native coordinate SVG: retired/added courtyard vs true top copper-clear subregion.
groups=[(before_u,'#acc6df'),(after_u,'#f29c65'),(top,'#37a063')];(C/'site.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="145 137 36 57" width="396" height="627"><rect x="145" y="137" width="36" height="57" fill="white"/>'+''.join('<path fill="'+color+'" stroke="#28323c" stroke-width=".06" fill-rule="evenodd" d="'+' '.join('M'+' L'.join(f'{x},{y}' for x,y in ring)+' Z' for poly in mod.geomcoords(g) for ring in poly)+'"/>' for g,color in groups)+'<g font-size="1" fill="#28323c"><text x="146" y="139">Before / trial / top-clear (green)</text><text x="146" y="193">HOLD — no edge or fuse change</text></g></svg>')
