#!/usr/bin/env python3
"""Independent X2 net-by-net copper boolean differences and cross-section occupancy (mm).
Runs on old AND new plots, not on source centrelines. Positive = copper added, negative = removed, drilled separately.
Sample lateral exposure/paired spacing along arcs and straights at <=0.10mm; discontinuities don't get averaged into Z.
"""
import collections,sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'argo-process'))
from plot_check import lookup,geom,read_x2,classify,MM
from shapely import union_all,LineString,Point
from shapely.geometry import GeometryCollection
import numpy as np,shapely

def layer(folder,ext):
    g=collections.defaultdict(list);lines=collections.defaultdict(list);pour=[]
    for o,a in read_x2(lookup(folder,'*.'+ext)):
        net=(a.get('.N') or ('?',))[0];c=geom(o);g[net].append(c)
        if classify(o)=='pour' and net in ('GND','+5V','+3V3'):pour.append(c)
        if classify(o)=='track' and net.endswith(('_N','_P')) and net.startswith(('USB','CTX','CRX','PCIE_','HDMI0_')):
            seg=o.approximate(max_error=.0002,unit=MM) if type(o).__name__=='Arc' else [o];ls=LineString([(seg[0].x1,seg[0].y1)]+[(s.x2,s.y2) for s in seg]);lines[net].append((ls,o.aperture.diameter))
    return {n:union_all(p) for n,p in g.items()},union_all(pour),lines

def run(old,new):
    out={};empty=GeometryCollection()
    for l in ['gtl','g1','g2','g3','g4','gbl']:
        o,_,_=layer(old,l);n,p,lines=layer(new,l);ds={}
        for net in sorted(o.keys()|n.keys()):
            a=o.get(net,empty);b=n.get(net,empty);added=b.difference(a).area;removed=a.difference(b).area
            if added+removed>.00001:ds[net]=[round(added,5),round(removed,5)]
        samples={}
        for net,ll in sorted(lines.items()):
            mate=net[:-1]+('P' if net.endswith('N') else 'N');dst=lines.get(mate,[]);stats=collections.defaultdict(lambda:np.zeros(4));other=union_all([s for s,w in dst]);
            for s,w in ll:
                if not s.length:continue
                steps=math.ceil(s.length/.1);pp=shapely.line_interpolate_point(s,(np.arange(steps)+.5)*s.length/steps);gap=shapely.distance(pp,other)-w;co=shapely.distance(pp,p)-w/2
                # Assume equal mate width for this screening statistic. Separate unusual launch widths, never label them as uniform pairs.
                nominal=.156 if abs(w-.138)<.00001 else .152;dl=s.length/steps;stats[f'{w:.3f}']+=[s.length,dl*np.count_nonzero(abs(gap-nominal)<=.015),dl*np.count_nonzero(co<=.13),dl*np.count_nonzero(co>=.49)]
            samples[net]={w:[round(float(x),4) for x in s] for w,s in stats.items()}
        out[l]=dict(net_area_mm2_added_removed=ds,sampled_length_mm_total_nominal_pair_close_side_open_side=samples)
    return out
if __name__=='__main__':print(json.dumps(run(*map(Path,sys.argv[1:])),indent=2,allow_nan=False))
