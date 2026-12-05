#!/usr/bin/env python3
"""Independently reconstruct conductive islands from this block's plotted image + drills.
Requires shapely >=2. Only accepts the primitive subset used by these plots; fails on
arcs/macros/clear polarity on copper rather than assuming their area. X2 net labels
are checked separately and NOT used to union copper or bridge layers.
"""
from pathlib import Path
import csv, collections, re, sys
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union

def coords(s):return tuple(map(float,s))
def getdrill(file,diam):
    s=file.read_text();assert 'METRIC\n' in s and re.findall(r'^T\d+C([.0-9]+)$',s,re.M)==[diam]
    return [(x,-y) for x,y in (coords(a) for a in re.findall(r'^X([-\d.]+)Y([-\d.]+)$',s,re.M))]
def read_copper(file):
    s=file.read_text();assert '%MOMM*%' in s and '%FSLAX46Y46*%' in s and '%TF.FilePolarity,Positive*%' in s
    shapes=[]; pads={};region=None;cur=None;ap={};tool=None;pad=None;net=None;seen=[]
    for l in s.splitlines():
        if l.startswith(('%AM','%LPC','%LR','%LM','%LS','G02','G03','%SR')):raise ValueError(f'unhandled CAM op: {l}')
        if m:=re.fullmatch(r'%ADD(\d+)([RC]),([0-9.]+)(?:X([0-9.]+))?\*%',l):
            t,kind,w,h=m.groups();ap[t]=(kind,float(w),float(h or w));continue
        if m:=re.fullmatch(r'D(\d+)\*',l):tool=ap[m[1]];continue
        if m:=re.match(r'%TO\.P,(CN[12]),(\d+)[,*]',l):pad=(m[1],int(m[2]));continue
        if m:=re.fullmatch(r'%TO.N,([^*]+)\*%',l):net=m[1];continue
        if l=='%TD*%':net=None;pad=None;continue
        if l=='G36*':region=[];continue
        if l=='G37*':
            assert len(region)>3 and region[0]==region[-1]
            # KiCad's single contour uses zero-width keyholes to encode anti-pads.
            shapes.append(Polygon(region).buffer(0));region=None;continue
        if m:=re.fullmatch(r'X(-?\d+)Y(-?\d+)D0([123])\*',l):
            q=int(m[1])/1e6,-int(m[2])/1e6;op=m[3]
            if region is not None:
                assert not region or op=='1';region.append(q)
            elif op=='3':
                kind,w,h=tool;x,y=q
                shapes.append(Point(q).buffer(w/2) if kind=='C' else box(x-w/2,y-h/2,x+w/2,y+h/2))
                if pad:
                    assert pad not in pads and kind=='R' and (w,h)==(.2,.7)
                    pads[pad]=(q,net);pad=None
            elif op=='1':
                assert tool[0]=='C' and cur;shapes.append(LineString([cur,q]).buffer(tool[1]/2))
            cur=q;continue
        if l.startswith(('X','Y','D0','%ADD')):raise ValueError(l)
    return unary_union(shapes),pads

def surface_flashes(file,macro,expected):
    s=file.read_text();assert macro in s
    points=set();active=False
    for l in s.splitlines():
        if re.fullmatch(r'D\d+\*',l): active=l=='D10*'
        if active and (m:=re.fullmatch(r'X(-?\d+)Y(-?\d+)D03\*',l)): points.add((int(m[1])/1e6,-int(m[2])/1e6))
    assert points==expected,file

def main(cam):
    def f(ext): a=list(cam.glob('*.'+ext));assert len(a)==1;return a[0]
    pth=getdrill(next(cam.glob('*-PTH.drl')),'0.300');npth=getdrill(next(cam.glob('*-NPTH.drl')),'2.700')
    assert len(pth)==len(set(pth))==57 and set(npth)=={(x,y) for x in (125.616,173.616) for y in (91.966,124.966)}
    drilled=unary_union([Point(q).buffer(.15) for q in pth]+[Point(q).buffer(1.35) for q in npth]);components=[];parent={};layer_at=[]
    for layer in ('gtl','g1','g2','g3','g4','gbl'):
        cu,ls=read_copper(f(layer));cu=cu.difference(drilled);geoms=list(cu.geoms) if cu.geom_type=='MultiPolygon' else [cu]
        offset=len(components);components.extend(geoms)
        def locate(q):
            hit=[offset+i for i,g in enumerate(geoms) if g.covers(Point(q))];assert len(hit)==1,(layer,q,hit);return hit[0]
        # Sample a point inside the annulus on each layer; join ONLY at measured PTHs.
        layer_at.append([locate((x+.20,y)) for x,y in pth]);assert layer=='gbl' or not ls
    def root(k):
        while k in parent:k=parent[k]
        return k
    for chain in zip(*layer_at):
        for a in chain[1:]:
            if root(a)!=root(chain[0]):parent[root(a)]=root(chain[0])
    with Path(__file__).with_name('cm5-pads.csv').open() as fp:rows=list(csv.DictReader(fp))
    islands=collections.defaultdict(set);nets=collections.defaultdict(set)
    for r in rows:
        k=(r['connector'],int(r['footprint_pad']));q=coords((r['pcb_x_mm'],r['pcb_y_mm']));n=r['net'];assert ls[k]==(q,n),(k,ls[k],q,n)
        i=root(locate(q));islands[i].add(n);nets[n].add(i)
    assert len(ls)==len(rows)==200 and len(nets)==143
    assert all(len(s)==1 for s in islands.values()),'plotted short'
    assert all(len(s)==1 for s in nets.values()),'plotted open'
    assert set(islands)=={root(i) for i in range(len(components))},'orphan copper'
    points={p for p,n in ls.values()};surface_flashes(f('gbp'),'%ADD10R,0.178886X0.626100*%',points)
    surface_flashes(f('gbs'),'%ADD10RoundRect,0.050000X-0.100000X-0.350000X0.100000X-0.350000X0.100000X0.350000X-0.100000X0.350000X0*%',points)
    print(f'CAM PASS: {len(rows)} identified socket flashes; 200 mask and 200 reduced paste openings; 4 NPTH, 57 PTH. Copper union across six images/barrels = {len(islands)} disjoint nets; zero opens, shorts or orphan copper.')
if __name__=='__main__':main(Path(sys.argv[1]))
