"""Two-sided area balance in one fixed window: subtract newly CONSUMED clear area, not just new body area.
Compare six registered films, drill shafts and fitted sites; data is plan geometry, not thermal permission.
"""
import gzip
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys
import pcbnew
from shapely import box, Polygon, union_all
from shapely.affinity import scale

R=Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R.parent/'manufacturing/size25'))
from cam_audit import read_x2,shape,ExcellonFile,MM
from fabstack import files
spec=importlib.util.spec_from_file_location('budget',R/'space-budget/area.py'); budget=importlib.util.module_from_spec(spec); spec.loader.exec_module(budget)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def js(p): return json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
def flip(g): return scale(g,xfact=1,yfact=-1,origin=(0,0))

def largest_rect(poly,step=.25):
    if poly.is_empty: return {'mm2':0,'XYXY_KiCad_mm':None}
    geom=flip(poly); a,b,c,d=geom.bounds; xs=range(math.floor(a/step),math.ceil(c/step)); ys=range(math.floor(b/step),math.ceil(d/step)); hh=[0]*len(xs); best=(0,None)
    for yi in ys:
        for j,xi in enumerate(xs):
            cell=box(xi*step,yi*step,(xi+1)*step,(yi+1)*step); hh[j]=hh[j]+1 if geom.covers(cell) else 0
        for j,h in enumerate(hh):
            if not h: continue
            l=r=j
            while l>0 and hh[l-1]>=h: l-=1
            while r+1<len(xs) and hh[r+1]>=h: r+=1
            size=h*(r-l+1)*step**2
            if size>best[0]: best=(size,[xs[l]*step,(yi+1-h)*step,(xs[r]+1)*step,(yi+1)*step])
    return {'mm2':best[0],'XYXY_KiCad_mm':best[1]}

def main():
    if not __debug__: raise SystemExit('refuse optimized Python')
    control,trial=map(Path,sys.argv[1:]); data=js(R/'space-budget/current/map.json'); A=js(R/'k301-relay/proof/assembly.json')
    boards=[R.parent/'hardware/size25-six/tidyboard.kicad_pcb',trial/'trial/hardware/size25-six/tidyboard.kicad_pcb']; dirs=[control/'films',trial/'films']; regs=[js(control/'register.json'),js(trial/'register.json')]
    assert [sha(f) for f in boards]==[v['board_sha256'] for v in regs]==[data['summary']['board_sha256'],js(R/'k301-relay/proof/attestation.json')['board']]
    # Non-K301 model boxes and poses were separately matched on all 246 other mounted refs.
    assert A['max_unchanged_corner_component_error_mm']==0 and A['unchanged_boxes']==246
    targets={'K301','R301','D301'}; sites=[{r:flip(union_all([Polygon(rings[0],rings[1:]) for rings in v['rings']])) for r,v in data['parts'].items()}]; sites.append(dict(sites[0]))
    b=pcbnew.LoadBoard(str(boards[1])); f=b.FindFootprintByReference('K301'); lo,hi=A['relay_bbox_xyz_y_up_mm']; sites[1]['K301']=flip(budget.shape(f.GetCourtyard(pcbnew.F_CrtYd))).union(box(lo[0],lo[1],hi[0],hi[1]))
    win=union_all([s[r] for s in sites for r in targets]); radius=.25; near=win.buffer(1); free={k:[] for k in ['top','through']}
    for s,film,reg in zip(sites,dirs,regs):
        assert reg['films_sha256']=={f.name:sha(f) for f in film.iterdir() if f.is_file()}
        obstacles={k:[] for k in free}
        for r,g in s.items():
            if near.intersects(g):
                obstacles['through'].append(g)
                if data['parts'][r]['side']=='top': obstacles['top'].append(g)
        def add(pr,top):
            g=shape(pr)
            if near.intersects(g):
                clipped=g.intersection(near); obstacles['through'].append(clipped)
                if top: obstacles['top'].append(clipped)
        for kind in ('PTH','NPTH'):
            for o in ExcellonFile.open(next(film.glob('*-'+kind+'.drl'))).objects:
                for pr in o.to_primitives(MM): add(pr,True)
        layers=files(film); assert len(layers)==6 and 'gtl' in layers
        for ext in layers:
            for o,_ in read_x2(next(film.glob('*.'+ext))):
                for pr in o.to_primitives(MM): add(pr,ext=='gtl')
        for k in free: free[k].append(win.difference(union_all(obstacles[k]).buffer(radius)))
    report={'scope':'union of both final K301/R301/D301 sites; every fitted site on relevant face(s), actual films including fills, both drills all reserved + 0.25 mm each. No reroute or thermal credit.','fixed_window_mm2':win.area,'clearance_mm':radius,'board_sha256':[r['board_sha256'] for r in regs]}
    for k,(old,new) in free.items():
        gain=new.difference(old).area; loss=old.difference(new).area; assert abs(gain-loss-(new.area-old.area))<1e-6
        report[k]={'control_clear_mm2':old.area,'trial_clear_mm2':new.area,'newly_clear_mm2':gain,'newly_blocked_mm2':loss,'net_clear_delta_mm2':gain-loss,'selected_vs_control_delta_mm2':0,'largest_newly_clear_0p25_grid_rectangle':largest_rect(new.difference(old))}
    print(json.dumps(report,indent=2))
if __name__=='__main__': main()
