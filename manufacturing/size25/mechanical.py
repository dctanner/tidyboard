"""Bind 248 STEP body AABBs and service strokes to exact registered profile. Conservative
AABBs can overstate curved/rotated projections: re-review a rejection with projected BReps.
Fitted boards cannot overlap while on a modeled panel. Not a supplier's panel sizes/yield.
"""
import argparse,hashlib,json,math,sys,itertools
from pathlib import Path
import pcbnew as k
from shapely import box,Polygon,union_all
from shapely.affinity import translate,rotate
from fabstack import require,sha
sys.path.append(str(Path(__file__).resolve().parents[2]/'review/render-assets'));from revision import count as expected_count
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'manufacturing/minsize/selected'));from panel import envelope,near0,dims
BASE='02330efa21136f02870e7faeba9f40fe3d5c5bf420d3c9717f33f4469f8579d7'; R=Path(__file__).resolve().parent

def analyse(board,gate,bodies,installed,calibrate=False):
    g=json.loads(gate.read_text());h=json.loads(bodies.read_text());ins=json.loads(installed.read_text());want=sha(board);require(ins['native_sha256']==h['board_sha256']==g['board_sha256']==want and ins['model_overlay_sha256']==h['overlay_sha256'],'model/board/outline mismatch');require(h['occurrences']==len(h['occurrence_boxes_xyz_y_up_mm'])==expected_count(want) and not h['boolean_failures'] and {tuple(x['refs']) for x in h['positive_common_volumes']}=={('CN1','MODULE1'),('CN2','MODULE1')},'fitted interference or missing mate')
    if calibrate:require(want==BASE and h['native_assembly_sha256']==json.loads((ROOT/'review/exact95/models/interference.json').read_text())['native_assembly_sha256'],'calibration only permitted on exact95 inspected STEP')
    b=k.LoadBoard(str(board));pcb,proxy=envelope(b); a=g['outline'];require(abs(pcb.area-a['dielectric_mm2'])<1e-7,'native profile drift');bb={r:box(m[0],-M[1],M[0],-m[1]) for r,(m,M) in h['occurrence_boxes_xyz_y_up_mm'].items()};actual=union_all([pcb,*bb.values()]);fab=union_all([actual,proxy]);over={r:v.difference(pcb).area for r,v in bb.items()};pkg=box(*actual.bounds);outside=actual.difference(pcb).area;area=pkg.area
    xyz=ins['installed_nominal_xyz_mm'];require(max(abs(e-f) for e,f in zip(xyz,dims(actual)))<.001,'installed XYZ/electrical frame differ')
    if not calibrate:
        bc=json.loads((R/'baseline-fitted.json').read_text()); require(bc['board_sha256']==BASE,'wrong exact95 comparator');regress={r:v for r,v in over.items() if v>bc['overhang_mm2_by_occurrence'].get(r,0)+.001}; regressed_projected_area=area-a['bbox_mm2']>bc['installed_xy_box_mm2']-bc['bbox_mm2']+.001
    else:regress={};regressed_projected_area=False
    layout=[]
    for W,H in ((250,250),(350,450),(460,610)):
        opts=[]
        for ang in (0,90):
            # Unmated populated-board AND conservative fixture envelope; entire bbox spacing guarantees separation.
            q=near0(rotate(fab,ang,origin=(0,0)));w,hgt=dims(q);nx=int((W-10+2.5)//(w+2.5));ny=int((H-22+2.5)//(hgt+2.5));region=box(5-1e-7,5-1e-7,W-5+1e-7,H-17+1e-7);copies=[];poses=[]
            for i,j in itertools.product(range(nx),range(ny)):
                x=5+i*(w+2.5);y=5+j*(hgt+2.5);part=translate(q,x,y);require(region.covers(part) and all(o.distance(part)>=2.5-1e-6 for o in copies),'panel interference');copies.append(part);poses.append([ang,x,y]);
            opts.append((len(copies),poses))
        count,poses=max(opts,key=lambda row:row[0]);require(count,'board does not fit fixture');layout.append(dict(panel_mm=[W,H],actual_grid_count=count,panels_for_good_units_at_100pct_yield={str(q):math.ceil(q/count) for q in (5,25,100)},positions_degrees_lower_left_mm=poses))
    return dict(board_sha256=want,model_sha256=h['native_assembly_sha256'],bbox_mm2=a['bbox_mm2'],actual_dielectric_mm2=pcb.area,installed_xyz_mm=xyz,installed_xy_box_mm2=area,service_xyz_mm=ins['conservative_simultaneous_service_xyz_mm'],support=g.get('support'),total_fitted_AABB_projection_outside_carrier_mm2=outside,overhang_mm2_by_occurrence={r:v for r,v in over.items() if v>.0000001},new_overhang_vs_exact95_mm2_regressions=regress,installed_minus_dielectric_bbox_increase_vs_exact95=regressed_projected_area,fitted_containment_screen_pass=not regress and not regressed_projected_area,assembled_panel_envelope_mm=dims(fab),achieved_panel_grids=layout,notes='Populated fixture incl seated module and conservative per-occurrence AABB, fp assembly envelope, 2.5 gap /5 edge /12 coupon band. 100% yield arithmetic; neither nesting optimum nor fab/fixture signoff. Service XYZ not reserved on assembly panel. Overhang screen bars adding overhang to save dielectric; independent of copper-size thresholds.')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('board',type=Path);p.add_argument('gate',type=Path);p.add_argument('bodies',type=Path);p.add_argument('installed',type=Path);p.add_argument('--calibrate',action='store_true');d=analyse(**vars(p.parse_args()));print(json.dumps(d,indent=2));sys.exit(not d['fitted_containment_screen_pass'])
