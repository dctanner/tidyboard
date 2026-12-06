#!/usr/bin/env python3
"""Independent plotted copper check. Gerbonara 1.6.3 + Shapely 2.2.0, no pcbnew or KiCad connectivity API.
Usage: cam_audit.py DIR_WITH_PLOTS all-pins.csv. Excellon PTH/NPTH must be separate.
Union actual artwork, subtract all drilled holes/slots, join layers at plated barrel walls only.
X2 pad identity labels are read AFTER geometric island union; never bridge by net identity.
"""
from pathlib import Path
import csv,sys,collections,math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'argo-process'))
from plot_check import read_x2,classify
from gerbonara import GerberFile,ExcellonFile
from gerbonara.utils import MM
from shapely import Point,LineString,Polygon,STRtree,union_all,get_parts

def shape(p):
    assert p.polarity_dark,'clear polarity unsupported in these copper plots'
    if type(p).__name__=='Circle':return Point(p.x,p.y).buffer(p.r,quad_segs=48)
    if type(p).__name__=='Line':return LineString(((p.x1,p.y1),(p.x2,p.y2))).buffer(p.width/2,quad_segs=48)
    if type(p).__name__=='Rectangle':
        # gerbonara 1.6.3 Rectangle.to_arc_poly returns its axis-aligned BBOX for rotated apertures.
        c,s=math.cos(p.rotation),math.sin(p.rotation)
        return Polygon([(p.x+c*x-s*y,p.y+s*x+c*y) for x,y in [(-p.w/2,-p.h/2),(-p.w/2,p.h/2),(p.w/2,p.h/2),(p.w/2,-p.h/2)]])
    if type(p).__name__=='Arc':
        # A circular Gerber stroke has a round aperture swept along the centerline.
        # Do not rely on arc-poly's end cap winding (drops copper on short imported arcs).
        r=math.hypot(p.x1-p.cx,p.y1-p.cy);t=math.atan2(p.y1-p.cy,p.x1-p.cx);u=math.atan2(p.y2-p.cy,p.x2-p.cx);s=-1 if p.clockwise else 1;delta=(s*(u-t))%(2*math.pi)
        if (p.x1,p.y1)==(p.x2,p.y2):delta=2*math.pi
        n=max(2,math.ceil(delta/max(.00001,2*math.acos(max(-1,1-.0001/max(r,.0001))))));xy=[(p.cx+r*math.cos(t+s*delta*i/n),p.cy+r*math.sin(t+s*delta*i/n)) for i in range(n+1)];xy[0]=(p.x1,p.y1);xy[-1]=(p.x2,p.y2)
        return LineString(xy).buffer(p.width/2,quad_segs=48)
    poly=p.to_arc_poly();outline=poly.approximate_arcs(.001).outline if any(poly.arc_centers) else poly.outline
    return Polygon(outline).buffer(0)
def main(cam,source,partitions=None):
    from fabstack import files
    films=files(cam)  # X2 identity and job contract, including inners 5/6 on eight copper
    active_by_layer={}  # Used only AFTER geometry union; no net-name bridges.
    bypin={(r['assembled_ref'],r['pad']):r['assembled_pcb_net'] for r in csv.DictReader(source.open())};island=[];parents={};pin_islands=collections.defaultdict(set);drilled=[]
    for kind in ('PTH','NPTH'):
        file=next(cam.glob('*-'+kind+'.drl'));drilled.append([shape(p) for o in ExcellonFile.open(file).objects for p in o.to_primitives(MM)])
    holes=union_all(drilled[0]+drilled[1]);barrels=[[] for _ in drilled[0]]
    for l in films:
        copper=[];pads=[];routed=[]
        for obj,attrs in read_x2(next(cam.glob('*.'+l))):
            shapes=[shape(p) for p in obj.to_primitives(MM)];copper.extend(shapes)
            if attrs.get('.N') and (type(obj).__name__=='Region' or classify(obj)=='track'):
                routed.append((attrs['.N'][0].replace('\\002C',','),union_all(shapes)))
            if attrs.get('.P') and attrs['.P'][1]:
                key=tuple(attrs['.P'][:2]);assert key in bypin,key
                if attrs.get('.N'):assert attrs['.N'][0].replace('\\002C',',') in (bypin[key],'N/C'),(key,attrs['.N'],bypin[key])
                pads.append((key,union_all(shapes)))
        # Same-layer copper areas only. No X2 net names, source netcodes or source tracks participate.
        geoms=[p for p in get_parts(union_all(copper).difference(holes)) if p.area>1e-9];tree=STRtree(geoms);offset=len(island);island+=geoms
        for i,hole in enumerate(drilled[0]):
            ring=hole.boundary.buffer(.0005)
            for j in tree.query(ring,predicate='intersects'):
                if geoms[j].intersection(ring).area>1e-7:barrels[i].append(offset+int(j))
        active_by_layer[l]=collections.defaultdict(set)
        for n,p in routed:
            if not n or n=='N/C':continue
            for j in tree.query(p,predicate='intersects'):
                if geoms[j].intersection(p).area>1e-7:active_by_layer[l][n].add(offset+int(j))
        for key,p in pads:
            matches=[offset+int(j) for j in tree.query(p,predicate='intersects') if geoms[j].intersection(p).area>1e-6];assert len(matches)==1,(l,key,matches);pin_islands[key].update(matches)
    def root(i):
        while i in parents:i=parents[i]
        return i
    for nodes in barrels:
        assert len(nodes)>=2,('unconnected plated barrel',nodes)
        for j in nodes[1:]:
            a,b=root(nodes[0]),root(j)
            if a!=b:parents[b]=a
    assert set(pin_islands)==set(bypin),('missing X2 pads',set(bypin)-set(pin_islands));nets=collections.defaultdict(set);tags=collections.defaultdict(set)
    for p,ids in pin_islands.items():
        n=bypin[p]
        for i in ids:nets[n].add(root(i));tags[root(i)].add(n)
    routed_isolation={}
    for l,groups in active_by_layer.items():
        # Pads/flashes alone are not eight-layer routing. At least one independently connected
        # functional route or plane on every layer; reject orphan or wrong-net labelled copper.
        assert groups,('blank/flash-only layer',l)
        for n,ids in groups.items():
            bad=[dict(area_mm2=island[i].area,bounds=island[i].bounds,physical_nets=sorted(tags.get(root(i),set()))) for i in ids if tags.get(root(i))!={n}]
            if bad:routed_isolation[f'{l}:{n}']=bad
    if partitions is not None:
        import hashlib,json
        groups=collections.defaultdict(list)
        for p,ids in pin_islands.items():
            for i in {root(i) for i in ids}:groups[i].append(list(p))
        records=sorted([dict(pins=sorted(p),labels=sorted(tags[i])) for i,p in groups.items()],key=lambda r:r['pins'])
        partitions.write_text(json.dumps(dict(components=records,padless_or_mislabelled_routes=routed_isolation,film_sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(cam.iterdir()) if f.is_file()}),indent=1)+'\n')
    opens={n:sorted(v) for n,v in nets.items() if len(v)!=1};shorts={i:sorted(v) for i,v in tags.items() if len(v)!=1}
    print(f'{len(drilled[0])} plated and {len(drilled[1])} nonplated hits/slots; {len(nets)} distinct named nets. Geometric opens: {opens}; geometric shorts: {shorts}')
    assert not opens and not shorts,'Plotted artwork connectivity screen failed'
    orphans={root(i) for i in range(len(island))}-set(tags)
    # Some mechanically drilled, unnumbered battery connector pegs have isolated plated pads by design.
    # Report all; never group an unlabelled island as ground or bridge it to a named net.
    assert not routed_isolation,('routed copper not on its named island',routed_isolation)
    print(f'CAM PASS: {len(films)} Gerber images, {len(drilled[0])} plated / {len(drilled[1])} nonplated drill hits/slots. {len(bypin)} numbered pin identities, {len(nets)} distinct nets. Zero geometric open or short on named nets. Unlabelled islands: {len(orphans)}.')
    for i in sorted(orphans):print('  unlabelled area representative bounds (mm):',tuple(round(v,3) for v in island[i].bounds))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]) if len(sys.argv)>3 else None)
