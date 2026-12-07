"""Check old registration, edge, custom exclusions and actual repour delta separately. Do not infer the pours are electrically identical."""
from geometry import *
import collections,json,hashlib
bs=[k.LoadBoard('hardware/'+d+'/tidyboard.kicad_pcb') for d in ['lowz-select','audio-select']];b0,b1=bs;f0,f1=[{f.GetReference():f for f in b.GetFootprints()} for b in bs];track=[{t.m_Uuid.AsString():t for t in b.GetTracks()} for b in bs];assert set(f1)-set(f0)==set(parts);poses=lambda f:(f.GetLayer(),xy(f.GetPosition()),f.GetOrientationDegrees(),f.GetFPIDAsString());assert all(poses(f)==poses(f1[r]) for r,f in f0.items());rem=[]
for i,t in track[0].items():
 if i not in track[1]:
  assert t.GetNetname() in ['GPIO18','GPIO19','GPIO20','GPIO21'] and t.GetLayer()==0 and all(101<x<108 and 124<y<131 for x,y in [xy(t.GetStart()),xy(t.GetEnd())]);rem.append([t.GetNetname(),xy(t.GetStart()),xy(t.GetEnd())]);continue
 q=track[1][i];assert t.GetStart()==q.GetStart() and t.GetEnd()==q.GetEnd() and (t.GetWidth(0)==q.GetWidth(0) if isinstance(t,k.PCB_VIA) else t.GetWidth()==q.GetWidth()) and t.GetNetname()==q.GetNetname() and t.GetLayer()==q.GetLayer()
 if isinstance(t,k.PCB_ARC):assert t.GetMid()==q.GetMid()
 if isinstance(t,k.PCB_VIA):assert (t.GetDrillValue(),t.GetFillingMode(),t.GetCappingMode())==(q.GetDrillValue(),q.GetFillingMode(),q.GetCappingMode())
assert len(rem)==9;edges=[]
for b in bs:
 sh=k.SHAPE_POLY_SET();b.GetBoardPolygonOutlines(sh,False);edges.append(s.union_all(list(polys(sh))))
assert edges[0].equals(edges[1]);z0,z1=[{z.m_Uuid.AsString():z for z in b.Zones()} for b in bs];changed={};
for i,z in z0.items():
 q=z1[i];assert z.GetNetname()==q.GetNetname() and z.GetIsRuleArea()==q.GetIsRuleArea() and list(z.GetLayerSet().Seq())==list(q.GetLayerSet().Seq()) and s.union_all(list(polys(z.Outline()))).equals(s.union_all(list(polys(q.Outline())))),(i,z.GetZoneName(),z.GetNetname(),q.GetNetname());
 if z.GetIsRuleArea():continue
 for l in ls:
  if not z.IsOnLayer(l):continue
  a,b=[s.union_all(list(polys(x.GetFilledPolysList(l)))) for x in (z,q)];delta=a.symmetric_difference(b).area
  if delta>1e-5:changed[(i,l)]=[z.GetNetname(),b1.GetLayerName(l),round(delta,5)]
print(json.dumps(dict(sha256=hashlib.sha256(Path('hardware/audio-select/tidyboard.kicad_pcb').read_bytes()).hexdigest(),original_registered_footprints=len(f0),old_tracks_except_J105_stubs_unchanged=len(track[0])-len(rem),deleted_J105_stubs=rem,edge_bounds_xy=edges[0].bounds,native_outline_area_mm2=edges[0].area,all_original_zone_boundaries_and_rule_areas_retained=len(z0),new_rule_areas=[q.GetZoneName() for i,q in z1.items() if i not in z0 and q.GetIsRuleArea()],new_copper_zones=[q.GetZoneName() for i,q in z1.items() if i not in z0 and not q.GetIsRuleArea()],original_fills_symmetric_difference_mm2_by_zone_and_layer=list(changed.values()),scope='UUID, position, native track centerline and barrel intent checks, not a blanket performance claim. Positive repour deltas require screening.'),indent=1))
