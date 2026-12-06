#!/usr/bin/env python3
"""Read only: same-site upper bound if three parts disappear, NOT routing or release credit."""
import hashlib,json,math,sys
from pathlib import Path
import numpy as np
import shapely as s
from shapely.affinity import scale
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'manufacturing/argo-process'))
from plot_check import read_x2,geom,classify,lookup,ExcellonFile
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_bytes())
gate=Path(sys.argv[1]); film=gate/'films'; G=load(gate/'gate.json'); m=load(root/'review/space-budget/current/map.json'); board=root/'hardware/size25-six/tidyboard.kicad_pcb'; assert G['board_sha256']==m['summary']['board_sha256']==sha(board)=='fc8a07c546285d876cad1a3d0f1eba0ed5c3009cfdfbfa03d3549a4eac1c081a'
ret={'K301','R301','D301'}; parts=m['parts']; poly=lambda v:s.union_all([s.Polygon(r[0],r[1:]) for r in v['rings']]); assert all(parts[r]['side']=='top' for r in ret)
site=s.union_all([poly(parts[k]) for k in ret]); neighbor=s.union_all([poly(v) for r,v in parts.items() if r not in ret and v['side']=='top']); margin=.25; grid=.20; region=site.buffer(2)

def pcb(g):return scale(g,xfact=1,yfact=-1,origin=(0,0))

def rect(poly):
    # Largest fully covered lattice-aligned rectangle: lower bound, no claim of exact continuous optimum.
    if poly.is_empty:return {}
    x0,y0,x1,y1=poly.bounds;x=np.arange(math.ceil(x0/grid),math.floor(x1/grid))*grid; y=np.arange(math.ceil(y0/grid),math.floor(y1/grid))*grid
    xx,yy=np.meshgrid(x,y); cells=s.box(xx,yy,xx+grid,yy+grid); s.prepare(poly); occ=s.covers(poly,cells);h=np.zeros(len(x)+1,int);best=(0,0,0,0,0)
    for j,row in enumerate(occ):
        h[:-1]=(h[:-1]+1)*row;stack=[]
        for i,v in enumerate(h):
            start=i
            while stack and stack[-1][1]>v:
                k,H=stack.pop();best=max(best,((i-k)*H,k,j+1-H,i,j+1));start=k
            if not stack or stack[-1][1]<v:stack.append((start,v))
    n,i,j,k,l=best
    if n==0:return {'mm2':0}
    b=s.box(x[i],y[j],x[k-1]+grid,y[l-1]+grid);assert poly.buffer(1e-8).covers(b)
    return {'mm2':round(b.area,4),'xyxy_mm':[round(t,4) for t in b.bounds]}

obst={'flash_or_track':[],'retained_zone':[],'other_hole':[]}; retired_pth=[]
for obj,attr in read_x2(lookup(film,'*.gtl')):
    ref=attr.get('.P',(None,))[0];g=pcb(geom(obj));
    if not g.intersects(region):continue
    if ref in ret:
        if ref=='K301':retired_pth.append(g.centroid)
        continue
    key='retained_zone' if type(obj).__name__=='Region' and classify(obj)=='pour' else 'flash_or_track';obst[key].append(g.intersection(region))
assert len(retired_pth)==8; nh=0
for kind in ('PTH','NPTH'):
    for obj in ExcellonFile.open(lookup(film,'*-'+kind+'.drl')).objects:
        g=pcb(geom(obj));
        if not g.intersects(region):continue
        if kind=='PTH' and any(p.distance(g.centroid)<.001 for p in retired_pth):nh+=1;continue
        obst['other_hole'].append(g)
assert nh==8

def measure(keys):
    o=s.union_all([g for k in keys for g in obst[k]]+[neighbor]);p=site.difference(o.buffer(margin));return {'outside_obstacles_mm2':round(p.area,4),'largest_connected_mm2':round(max((q.area for q in s.get_parts(p)),default=0),4),'largest_contained_grid_rect':rect(p)}
P=load(gate/'partitions.json'); target={('K301','11'),('K301','12'),('K301','14'),('U101','19')}; groups=[c for c in P['components'] if target.intersection(map(tuple,c['pins']))];assert len(groups)==4
print(json.dumps(dict(board_sha=sha(board),six_copper_cam={k:G[k] for k in ['stack','numbered_identities','native_pcb_and_xml_pin_agreement','pure_named_islands','drills','release']},film_groups=groups,front_film_sha256=sha(lookup(film,'*.gtl')),k301_region_sites_mm2={r:round(poly(parts[r]).area,4) for r in sorted(ret)},current_same_face_union_mm2=round(site.area,4),after_same_face_union_mm2=round(site.area,4),actual_reclaimed_usable_mm2=0,outline_change_mm2=0,clearance_screen_mm=margin,lattice_mm=grid,hypothetical_delete_only_not_usable_credit={'keep_pours':measure(obst),'allow_repour_only':measure(('flash_or_track','other_hole'))},notes='Board XY mm. Same top-face fitted-box ∪ courtyard windows. Hypothetical subtraction discards ONLY retired land flashes, holes and own fitted envelopes; keeps old tracks, other vias, pads, neighbors, drills. Allow-repour screen excludes GND/zone artwork only. Neither screen validates landing/spreading/reroutes, internal drill access, DRC, thermal copper or case. No variant and no free pocket on fitted board.'),indent=2))
