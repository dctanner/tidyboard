"""Compare the selected board to d2847e3 native and all six actual X2 images.
Usage: densify_audit.py base.kicad_pcb revised.kicad_pcb base-CAM final-CAM
"""
import sys,json,hashlib
from pathlib import Path
import pcbnew as k
from shapely import Point,Polygon,box,union_all
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'manufacturing/si'))
from artwork import layer

def critical(n):return n.startswith(('USB','CTX','CRX','PCIE_','HDMI0_')) and n.endswith(('_P','_N'))
def audit_board(path):
 b=k.LoadBoard(str(path));sh=k.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(sh,False) and sh.OutlineCount()==1;polygon=Polygon([tuple(v/1e6 for v in p) for p in sh.COutline(0).CPoints()]);assert polygon.is_valid
 tracks={t.m_Uuid.AsString():(t.GetNetname(),t.GetClass(),tuple(t.GetLayerSet().Seq()),tuple(t.GetStart()),tuple(t.GetEnd()),tuple(t.GetMid()) if isinstance(t,k.PCB_ARC) else None,(t.GetWidth(k.F_Cu),t.GetDrillValue()) if isinstance(t,k.PCB_VIA) else t.GetWidth()) for t in b.GetTracks() if critical(t.GetNetname())}
 holes={}; bodies=[]
 for f in b.GetFootprints():
  z=f.GetBoundingBox(False,False);bodies.append((f.GetReference(),box(*[v/1e6 for v in (z.GetLeft(),z.GetTop(),z.GetRight(),z.GetBottom())])))
 for r in ('H1','H2','H3','H4'):
  f=b.FindFootprintByReference(r);pad=list(f.Pads())[0];assert pad.GetAttribute()==k.PAD_ATTRIB_NPTH;d=pad.GetDrillSize().x/1e6;xy=tuple(v/1e6 for v in pad.GetPosition());pt=Point(*xy);cd,ref=min((pt.distance(g),s) for s,g in bodies if s!=r);assert cd>=3.25
  holes[r]=dict(xy_mm=xy,diam_mm=d,bore_to_profile_mm=round(pt.distance(polygon.boundary)-d/2,4),nearest_other_fp_bbox_mm=round(cd,4),nearest_ref=ref)
 cm=b.FindFootprintByReference('MODULE1');posts=sorted([tuple(p.GetPosition()) for p in cm.Pads()]);return tracks,posts,dict(native_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bbox_mm=polygon.bounds,dimensions_mm=[round(polygon.bounds[i+2]-polygon.bounds[i],4) for i in (0,1)],area_mm2=round(polygon.area,4),battery_holes=holes)

def run(base,rev,oldcam,newcam,fillet=False):
 ot,op,old=audit_board(base);nt,np,new=audit_board(rev);assert ot==nt and op==np
 # Independently compare positive material in the old/new plotted RF conductors
 # and the GND artwork in their projected 0.6-mm near field on both reference planes.
 window=[];delta={};planes={}
 for ext in ['gtl','g1','g2','g3','g4','gbl']:
  a,_,_=layer(oldcam,ext);b,_,_=layer(newcam,ext);names=[n for n in set(a)|set(b) if critical(n)];d=sum(a[n].symmetric_difference(b[n]).area for n in names);assert d<.00001,(ext,d);delta[ext]=dict(named_HS_polygons=len(names),symmetric_difference_mm2=d);window.extend(b[n] for n in names)
  if ext in ('g1','g4'):planes[ext]=(a['GND'],b['GND'])
 region=union_all(window).buffer(.6);near={};added={};lost={}
 for l,(g,h) in planes.items():
  a=g.intersection(region);b=h.intersection(region);plus=b.difference(a);minus=a.difference(b);added[l]=plus.area;lost[l]=minus.area;near[l]=plus.area+minus.area
  if fillet:
   # Actual X2-only increase at the old upper carrier's concave corner.
   # Never waive a missing return or a change elsewhere in the 0.6 mm corridor.
   assert minus.area<.000001 and plus.area<.042 and plus.difference(box(135.50,-88.31,136.63,-88.24)).area<.000001,(l,plus.area,minus.area)
  else:assert near[l]<.0001,(l,near[l])
 return dict(base=old,revised=new,CM5_pad_positions_nm=op,unchanged_critical_native_tracks_arcs_vias=len(nt),actual_X2=delta,near_field_GND_artwork_symmetric_difference_mm2=near,near_field_GND_added_mm2=added,near_field_GND_removed_mm2=lost,limitations='Nominal CAM geometry; not roughness, impedance, SI signoff, a pass on thermal load, or enclosure/torque qualification.')
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('paths',nargs=4,type=Path);p.add_argument('--allow-hdmi-fillet',action='store_true');a=p.parse_args();print(json.dumps(run(*a.paths,fillet=a.allow_hdmi_fillet),indent=2))
