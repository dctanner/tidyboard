"""Placement/dielectric inventory. Project the locked source STEP boxes by the
actual rigid per-reference native moves. XY envelope screen, not a fresh STEP
collision/interference sign-off. The only face swap mirrors about the Q201 pad row.
"""
import sys,json,csv,math,hashlib
from pathlib import Path
import pcbnew as k, shapely as s
from shapely.affinity import translate,scale,rotate
root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root/'review/space-budget'));from importlib.util import spec_from_file_location,module_from_spec
spec=spec_from_file_location('space',root/'review/space-budget/area.py');sp=module_from_spec(spec);spec.loader.exec_module(sp)
base=root/'hardware/size25-six/tidyboard.kicad_pcb';src=k.LoadBoard(str(base));F0={f.GetReference():f for f in src.GetFootprints()};load=lambda p:json.loads(p.read_bytes());body=load(root/'review/harness-fuse/proof/solid-fit.json');H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert body['board_sha256']==H(base);bay=s.box(*load(root/'review/harness-fuse/proof/local-area.json')['retired_courtyard_bounds_mm']);bb=body['occurrence_boxes_xyz_y_up_mm'];assert len(bb)==247;loc=lambda f:tuple(v/1e6 for v in f.GetPosition());src_occ=None;results={}
for path in [base,*map(Path,sys.argv[1:])]:
 b=k.LoadBoard(str(path));F={f.GetReference():f for f in b.GetFootprints()};outline=sp.outline(b);parts={};groups={'top':[],'bottom':[]};side={};pol={};win={};r2=lambda n:round(n,4)
 for r,(lo,hi) in bb.items():
  f0,f=F0[r],F[r];assert f.GetFPIDAsString()==f0.GetFPIDAsString();old=loc(f0);new=loc(f);off=tuple(c-a for a,c in zip(old,new));g=s.box(lo[0],-hi[1],hi[0],-lo[1]);
  if f.IsFlipped()!=f0.IsFlipped():
   assert r in {'Q201','D301','R301'};g=rotate(g,f0.GetOrientationDegrees(),origin=old);g=scale(g,1,-1,origin=old);g=rotate(g,-f.GetOrientationDegrees(),origin=old)
  else:assert f.GetOrientationDegrees()==f0.GetOrientationDegrees()
  g=translate(g,*off);cr=sp.shape(f.GetCourtyard(k.B_CrtYd if f.IsFlipped() else k.F_CrtYd));site=cr.union(g).intersection(outline);ss='bottom' if f.IsFlipped() else 'top';groups[ss].append(site);side[r]=ss;parts[r]=site;pol[r]=g;w=bay.intersection(site).area
  if w>.0001:win[r]={'side':ss,'site_mm2':r2(w),'body_bbox_mm2':r2(bay.intersection(g).area),'courtyard_mm2':r2(bay.intersection(cr).area)}
 o={ss:s.union_all(gs) for ss,gs in groups.items()};W,Hh=outline.bounds[2]-outline.bounds[0],outline.bounds[3]-outline.bounds[1];area=W*Hh-(4-math.pi)*2.5**2
 if src_occ is None:src_occ=o;src_area=area;src_parts=parts.copy();src_sides=side.copy()
 opp={ss:r2(o[ss].difference(src_occ[ss]).area) for ss in o};freed={ss:r2(src_occ[ss].difference(o[ss]).area) for ss in o};box=s.union_all([outline,*pol.values()]).bounds
 results[path.parent.name]=dict(native_sha256=H(path),fitted=247,board_WH_mm=[r2(W),r2(Hh)],arc_area_mm2=r2(area),laminate_saved_mm2=r2(src_area-area),laminate_saved_pct=r2((1-area/src_area)*100),unmated_XY_board_and_body_bounds_mm=[r2(x) for x in box],unmated_XY_WH_mm=[r2(box[2]-box[0]),r2(box[3]-box[1])],by_face_occupied_mm2={ss:r2(g.area) for ss,g in o.items()},by_face_previously_occupied_now_clear_mm2=freed,by_face_previously_clear_now_occupied_mm2=opp,bay_components=win,bay_bottom_body_courtyard_union_mm2=r2(o['bottom'].intersection(bay).area),bay_top_body_courtyard_union_mm2=r2(o['top'].intersection(bay).area))
print(json.dumps(dict(notes='Source fitted body bounding boxes rigidly carried by native footprint. Site = shape union courtyard, clipped to outline. No harness/service/panel volume credited. Relocations are not additional laminate savings.',historical_F201_bay_area_mm2=bay.area,boards=results),indent=2))
