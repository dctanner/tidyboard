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

LIFT=float(os.getenv('LIFT','5'))
def lift(p,n=''):
    x,y=(a/1e6 for a in p)
    if n=='/battery/CHARGE_BAT' and (x,y)==(169.737501,175.2375):return vec(1.5,-3.8)
    if n.startswith('/battery/'):return vec(0,0)
    if 136.15<y<174.9 and x<=160.9:return vec(0,-LIFT)
    if y>=174.9 and x<174:return vec(0,-LIFT)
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
        p=f.GetPosition();f.Move(delta(p)+lift(p))
    tracks=list(b.GetTracks())
    for t in tracks:
        a,c=t.GetStart(),t.GetEnd();n=t.GetNetname()
        if n=='/battery/RAW_NEG' and t.GetLayer()==k.F_Cu and max(a.y,c.y)>=190e6 and min(a.x,c.x)>240e6:
            b.Remove(t);t.thisown=False;continue
        if t.GetLayer()==k.In2_Cu and a.x>222e6 and max(a.y,c.y)<161e6 and (n in ('GND','/battery/TS_BMS') or n=='/battery/RAW_NEG' and max(a.x,c.x)<236e6):
            b.Remove(t);t.thisown=False;continue
        a,c=t.GetStart(),t.GetEnd();d,e=delta(a)+lift(a,n),delta(c)+lift(c,n)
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
    reprobe={'55d77a6b-2c42-57ab-ae74-99653874cb63','d11aa470-42c0-50a8-9b85-136332629f02','23cb9818-10e0-5230-b507-4d073e7e60d7','20773f32-58f0-53c7-a46d-0f884a97110c','4531df2d-13ea-52e6-b6bd-c0f1357329a6'}
    for t in tracks:
        key=t.m_Uuid.AsString()
        if key not in reprobe:continue
        a,c=(k.VECTOR2I(*p) for p in (t.GetStart(),t.GetEnd()))
        bends={'4531':[(171,150.8)],'55d7':[(170,147)],'d11a':[(123,145),(114.672,156)],'23cb':[(145.4,129.262),(139,130.4),(136,132.0)],'2077':[(145.4,130.142),(140,131.1)]}
        pts=[a,*[vec(*p) for p in bends[key[:4]]],c];t.SetEnd(pts[1]);
        for i,(p,q) in enumerate(zip(pts[1:],pts[2:])):
            u=t.Duplicate();u.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,f'densify:{key}:{i}'))));u.SetStart(p);u.SetEnd(q);b.Add(u)
    for s in b.GetDrawings():
        if s.GetLayer()==k.Edge_Cuts:
            a,c=s.GetStart(),s.GetEnd()
            def edge(p):
                x,y=(v/1e6 for v in p)
                return vec(263+DX if x==263 else x,213.5-LIFT if y==213.5 else 206.35 if y==207.35 else 130+min(0,DY) if x>=208.5 and y==130 else y)
            s.SetStart(edge(a));s.SetEnd(edge(c))
        else:
            p=s.GetPosition();s.Move(delta(p)+lift(p))
            if s.GetClass()=='PCB_TEXT' and s.GetText().startswith('J401 CHG'):s.Move(vec(-1,-.8))
    for z in b.Zones():
        poly=z.Outline();assert poly.OutlineCount()==1
        bb=z.GetBoundingBox()
        if bb.GetLeft()<174e6 and bb.GetTop()>135.1e6 and bb.GetRight()<175e6:
            z.Move(vec(0,-LIFT));continue
        for i,p in enumerate(list(poly.COutline(0).CPoints())):
            if p.x>=260e6:poly.SetVertex(i,p+vec(DX,min(0,DY) if p.y<=130e6 else 0))
    b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(dst),b)
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('src',type=Path);ap.add_argument('dst',type=Path);a=ap.parse_args();run(a.src,a.dst)
