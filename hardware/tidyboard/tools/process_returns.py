#!/usr/bin/env python3
"""Find actual reference interruptions, not just average copper occupancy.

Clip actual X2 route centerlines against layer-specific named copper minus all
plated/nonplated holes. Report continuous projected gaps and return-barrel
proximity; neither proves AC return current, field impedance or eye quality.
All coordinates are Gerber X,Y (mm). Requires the registered native hole map.
"""
import json,math,re,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'manufacturing/argo-process'))
from plot_check import read_x2,geom,classify,lookup
from gerbonara import ExcellonFile
from gerbonara.utils import MM
from shapely import union_all,line_merge,LineString,Point,get_parts

def screen(cam,holes):
    cuts=union_all([geom(o) for suffix in ['PTH','NPTH'] for o in ExcellonFile.open(lookup(cam,'*-'+suffix+'.drl')).objects]);layers={};plane={};features={};trans=[]
    for lay,net in [('g1','GND'),('g3','+5V'),('g4','GND')]:plane[lay]=union_all([geom(o) for o,a in read_x2(lookup(cam,'*.'+lay)) if a.get('.N')==(net,)]).difference(cuts)
    for layer,refs in [('gtl',['g1']),('g2',['g1','g3']),('gbl',['g4'])]:
        bynet={}
        for o,a in read_x2(lookup(cam,'*.'+layer)):
            n=(a.get('.N') or ('',))[0]
            if classify(o)!='track' or not n.endswith(('_N','_P')) or not n.startswith(('CTX','CRX','USB','HDMI0_','PCIE_')):continue
            segments=o.approximate(max_error=.0005,unit=MM) if type(o).__name__=='Arc' else [o]
            bynet.setdefault(n,[]).extend(LineString([(s.x1,s.y1),(s.x2,s.y2)]) for s in segments)
        for n,items in bynet.items():
            trace=line_merge(union_all(items));features[layer,n]=trace
            for ref in refs:
                gaps=[l for l in get_parts(line_merge(trace.difference(plane[ref]))) if l.geom_type=='LineString' and l.length>0];gaps.sort(key=lambda l:-l.length)
                layers.setdefault(layer,{})[n+':'+ref]=dict(net=n,reference=ref,mm=round(trace.length,4),percent=round(100*trace.intersection(plane[ref]).length/trace.length,2),gaps_over_0p3mm=sum(g.length>.3 for g in gaps),longest=dict(mm=round(gaps[0].length,4),start=[round(z,4) for z in gaps[0].coords[0]],end=[round(z,4) for z in gaps[0].coords[-1]]) if gaps else None)
    grounds=[h for h in holes if h['net']=='GND' and h['kind'] in ['via','PTH']]
    for h in holes:
        if h['kind']!='via':continue
        point=Point(h['x'],h['y']);hit=sorted(layer for (layer,n),geom_ in features.items() if n==h['net'] and point.distance(geom_)<.31)
        if len(hit)<2:continue
        g=min(grounds,key=lambda r:math.hypot(r['x']-h['x'],r['y']-h['y']));trans.append(dict(net=h['net'],xy=[h['x'],h['y']],layers=hit,nearest_gnd_barrel=g['id'],distance_mm=round(math.hypot(g['x']-h['x'],g['y']-h['y']),4)))
    return dict(coverage=layers,transition_proximity=sorted(trans,key=lambda r:-r['distance_mm']))
if __name__=='__main__':print(json.dumps(screen(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_text())),indent=2))
