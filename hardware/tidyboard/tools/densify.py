"""Native post-process on d2847e3 joined board. Work on an independent checkout.
Only low-cost interfaces are stretched; device pad groups keep their geometry.
"""
import argparse,hashlib
from pathlib import Path
import pcbnew as k

def vec(x,y):return k.VECTOR2I(round(x*1e6),round(y*1e6))
import os
DX,DY,FX,FY=[float(os.getenv(k,v)) for k,v in [('DX',-18),('DY',0),('FX',-6),('FY',4)]]
def delta(p):
    x,y=(a/1e6 for a in p)
    if 222<x<245 and y<143:return vec(-4,0)
    if x>=255 and y>=200:return vec(DX,-26)
    if (x,y)==(221.75,185.75):return vec(-6,-5)
    if (x,y)==(221.75,193.25):return vec(-6,4.5)
    if (x,y)==(218,196.25):return vec(-6,5)
    if (x,y)==(185.75,196.25):return vec(0,5)
    if (x,y)==(243,191):return vec(263+DX-16.35-243,2.5)
    if (x,y)==(235.8,191):return vec(263+DX-16.35-235.8,9.7)
    if (x,y) in [(217.08,191),(217.08,187.6),(227,191),(227,187.6)]:return vec(FX,FY)
    if y>=177 and 210<x<231:return vec(-6,0)
    if x>222:return vec(DX,DY)
    return vec(0,0)

def find_path(b,a,c,layer,code,width):
    # Two/three straight trace legs in the probe fanout; reject foreign
    # drill/land envelopes and solid track artwork, then run native DRC.
    from shapely.geometry import LineString,box
    from shapely.ops import unary_union
    aa,cc=tuple(a),tuple(c);left=min(a.x,c.x)-10e6;right=max(a.x,c.x)+10e6;top=min(a.y,c.y)-10e6;bottom=max(a.y,c.y)+10e6
    gs=[]
    for ob in [*b.GetPads(),*b.GetTracks()]:
        if not ob.IsOnLayer(layer) or ob.GetNetCode()==code:continue
        bb=ob.GetBoundingBox();x,y,X,Y=bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom()
        if X<left or x>right or Y<top or y>bottom:continue
        if ob.GetClass()=='PCB_TRACK':g=LineString([tuple(ob.GetStart()),tuple(ob.GetEnd())]).buffer(ob.GetWidth()/2)
        else:g=box(x,y,X,Y)
        gs.append(g.buffer(width/2+320000))
    geom=unary_union(gs)
    def clear(p,q):return not LineString([p,q]).intersects(geom)
    if clear(aa,cc):return [a,c]
    mids=[(1000000*x,1000000*y) for x in range(int(left/1e6)+1,int(right/1e6)) for y in range(int(top/1e6)+1,int(bottom/1e6))];import math
    mids.sort(key=lambda p:math.dist(p,aa)+math.dist(p,cc));u=[p for p in mids if clear(aa,p)];v=[p for p in mids if clear(p,cc)];vs=set(v)
    for p in u:
        if p in vs:return [a,k.VECTOR2I(*p),c]
    for p in u:
        for q in v:
            if clear(p,q):return [a,k.VECTOR2I(*p),k.VECTOR2I(*q),c]
    raise ValueError(('probe routing blocked',aa,cc))

def run(src,dst):
    b=k.LoadBoard(str(src));codes={p.GetNetname():p.GetNetCode() for p in b.GetPads()}
    for f in b.GetFootprints():
        if f.GetReference()=='J201':f.Rotate(f.GetPosition(),k.EDA_ANGLE(90,k.DEGREES_T))
        f.Move(delta(f.GetPosition()))
    tracks=list(b.GetTracks())
    for t in tracks:
        a,c=t.GetStart(),t.GetEnd();n=t.GetNetname()
        if n=='/battery/RAW_NEG' and t.GetLayer()==k.F_Cu and max(a.y,c.y)>=190e6 and min(a.x,c.x)>240e6:
            b.Remove(t);t.thisown=False;continue
        if t.GetLayer()==k.In2_Cu and a.x>222e6 and max(a.y,c.y)<161e6 and (n in ('GND','/battery/TS_BMS') or n=='/battery/RAW_NEG' and max(a.x,c.x)<236e6):
            b.Remove(t);t.thisown=False;continue
        a,c=t.GetStart(),t.GetEnd();d,e=delta(a),delta(c)
        if d==e:t.Move(d)
        else:
            assert t.GetClass()=='PCB_TRACK';t.SetStart(a+d);t.SetEnd(c+e)
    # J203 is a low-current probe/thermistor socket. Re-land its three
    # severed branches to their original BMS vias, never to a remote return.
    import uuid
    for net,start,end,layer in [('/battery/RAW_NEG',(243,191),(244,186.9625),k.F_Cu),('GND',(232,138),(235.175,158),k.In4_Cu),('/battery/TS_BMS',(230,138),(233.175,153),k.In1_Cu),('/battery/RAW_NEG',(228,138),(235.175,155),k.In4_Cu)]:
        a=vec(*start);c=vec(*end);a+=delta(a);c+=delta(c);width=3500000 if layer==k.F_Cu else 250000
        pts=[a,c] if layer==k.F_Cu else find_path(b,a,c,layer,codes[net],width)
        for i,(p,q) in enumerate(zip(pts,pts[1:])):
            t=k.PCB_TRACK(b);t.SetLayer(layer);t.SetNetCode(codes[net]);t.SetWidth(width);t.SetStart(p);t.SetEnd(q);t.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,f'densify:{layer}:{net}:{i}'))));b.Add(t)
    for s in b.GetDrawings():
        if s.GetLayer()==k.Edge_Cuts:
            a,c=s.GetStart(),s.GetEnd()
            def edge(p):
                x,y=(v/1e6 for v in p)
                return vec(263+DX if x==263 else x,130+min(0,DY) if x>=208.5 and y==130 else y)
            s.SetStart(edge(a));s.SetEnd(edge(c))
        else:
            s.Move(delta(s.GetPosition()))
            if s.GetClass()=='PCB_TEXT' and s.GetText().startswith('J401 CHG'):s.Move(vec(-1,-.8))
    for z in b.Zones():
        poly=z.Outline();assert poly.OutlineCount()==1
        for i,p in enumerate(list(poly.COutline(0).CPoints())):
            if p.x>=260e6:poly.SetVertex(i,p+vec(DX,min(0,DY) if p.y<=130e6 else 0))
    b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(dst),b)
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('src',type=Path);ap.add_argument('dst',type=Path);a=ap.parse_args();run(a.src,a.dst)
