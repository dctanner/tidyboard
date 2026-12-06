#!/usr/bin/env python3
"""Copper flight-length proxy, not matched connector/contact delay. Find shortest pad-to-pad paths,
never sum both branches or charge through-barrel height to a via connecting only internal layers.
Near-coincident centreline endpoints on the same layer may join within 2um (import rounding).
"""
import math,collections,heapq,json,sys
from pathlib import Path
import pcbnew as k
from shapely.geometry import Point, LineString
B=Path(__file__).resolve().parents[2]/'hardware/tidyboard';src=Path(sys.argv[1]) if len(sys.argv)>1 else B/'tidyboard.kicad_pcb';b=k.LoadBoard(str(src));xy=lambda v:tuple(i/1e6 for i in v)
sys.path.insert(0,str(B/'tools'));from fabstack import native
HEIGHT=dict(zip(b.GetEnabledLayers().CuStack(),native(src)['mm_center_depths_from_L1'],strict=True))
def graph(net):
    g=collections.defaultdict(list);via=[];pads={};segments=[];vertices=set()
    def join(a,b,d,h=0):g[a].append((b,d,h));g[b].append((a,d,h))
    for t in b.GetTracks():
        if t.GetNetname()!=net:continue
        if isinstance(t,k.PCB_VIA):via.append((xy(t.GetPosition()),t.GetWidth(k.F_Cu)/2e6));continue
        l=t.GetLayer();assert l in HEIGHT; a=xy(t.GetStart());c=xy(t.GetEnd());points=[a,c];length=t.GetLength()/1e6
        if isinstance(t,k.PCB_ARC):
            o=xy(t.GetCenter());r=math.dist(a,o);start=math.atan2(a[1]-o[1],a[0]-o[0]);sw=t.GetAngle().AsRadians();steps=max(2,math.ceil(abs(sw)/.025));points=[a,*[(o[0]+r*math.cos(start+sw*i/steps),o[1]+r*math.sin(start+sw*i/steps)) for i in range(1,steps)],c]
        segments.append((l,LineString(points),length,t.GetWidth()/2e6));vertices.update([(l,*a),(l,*c)])
    # Imported donor has some endcaps meeting with NO coincident centreline (and centreline-to-barrel lands).
    # Bridge just a genuine end-to-end pad overlap, charging its full projected distance, not a zero-cost net-name hop.
    for i,(l,line,_,rad) in enumerate(segments):
        for m,other,_,rad2 in segments[:i]:
            if m!=l:continue
            d,a,c=min((math.dist(a,c),a,c) for a in (line.coords[0],line.coords[-1]) for c in (other.coords[0],other.coords[-1]));
            if .002<d<=rad+rad2-.0001:join((l,*a),(m,*c),d)
    for v,r in via:
        layers=[]
        for l,line,_,w in segments:
            d=line.distance(Point(v))
            if d<=r+w-.0002:
                layers.append(l);q=tuple(line.interpolate(line.project(Point(v))).coords[0]);vertices.add((l,*q));join((l,*v),(l,*q),d)
        layers=sorted(set(layers)|{l for pad in b.GetPads() if pad.GetNetname()==net and pad.HitTest(k.VECTOR2I(round(v[0]*1e6),round(v[1]*1e6))) for l in HEIGHT if pad.IsOnLayer(l)});
        for l in layers:vertices.add((l,*v))
        for i,l in enumerate(layers):
            for m in layers[i+1:]:join((l,*v),(m,*v),0,abs(HEIGHT[m]-HEIGHT[l]))
    for l,line,d,_ in segments:
        spans=sorted((line.project(Point(x,y)),(l,x,y)) for L,x,y in vertices if l==L and line.distance(Point(x,y))<=.002)
        for (a,u),(c,v) in zip(spans,spans[1:]):join(u,v,(c-a)*d/max(line.length,1e-12))
    for p in b.GetPads():
        if p.GetNetname()!=net:continue
        label=p.GetParentFootprint().GetReference()+'.'+p.GetNumber();pads[label]=p
        for v in vertices:
            if p.IsOnLayer(v[0]) and p.HitTest(k.VECTOR2I(round(v[1]*1e6),round(v[2]*1e6))):join(label,v,math.dist(v[1:],xy(p.GetPosition())))
    return pads,g

def route(g,a,z):
    todo=[(0,0,0,0,a)];ds={a:0};i=0
    while todo:
        cost,d,h,_,u=heapq.heappop(todo)
        if cost!=ds[u]:continue
        if u==z:return round(d,5),round(h,5)
        for v,dd,hh in g[u]:
            nc=cost+dd+hh
            if nc+1e-10<ds.get(v,1e10):i+=1;ds[v]=nc;heapq.heappush(todo,(nc,d+dd,h+hh,i,v))
    raise ValueError((a,z,'no centreline path'))
rows=[]
for stem in ['USB2','USB31_D','USB30_D','PCIE_TX','PCIE_RX','PCIE_CLK','HDMI0_CLK','HDMI0_TX0','HDMI0_TX1','HDMI0_TX2']:
    pair={}
    for pol in 'PN':
        net=stem+'_'+pol;p,g=graph(net)
        cn=[u for u in p if u.startswith('CN2.')];assert len(cn)==1,(net,p.keys());others=sorted(u for u in p if u not in cn and not u.startswith('D530.'));pair[pol]=[(cn[0],u,*route(g,cn[0],u)) for u in others]
    for a,z in zip(pair['P'],pair['N']):
        if stem.startswith('USB'):assert a[1].split('.')[1][0]==z[1].split('.')[1][0]
        rows.append(dict(channel=stem,P=a,N=z,planar_P_minus_N_mm=round(a[2]-z[2],5),vertical_P_minus_N_mm=round(a[3]-z[3],5),length_proxy_skew_mm=round(a[2]+a[3]-z[2]-z[3],5)))
if '--mux' in sys.argv[2:]:
    # A switch is not a copper short: measure six distinct P/N spans to/from U22.
    for stem in ['USB31_TX','USB31_RX','CTX1','CTX2','CRX1','CRX2']:
        pair=[]
        for pol in 'PN':
            p,g=graph(stem+'_'+pol);endpoints=('CN2.','U22.') if stem.startswith('USB31_') else ('U22.','J611.');a,z=([i for i in p if i.startswith(pref)] for pref in endpoints);assert len(a)==len(z)==1;pair.append((a[0],z[0],*route(g,a[0],z[0])))
        a,z=pair;rows.append(dict(channel=stem,P=a,N=z,planar_P_minus_N_mm=round(a[2]-z[2],5),vertical_P_minus_N_mm=round(a[3]-z[3],5),length_proxy_skew_mm=round(a[2]+a[3]-z[2]-z[3],5)))
print(json.dumps(rows,indent=2))
