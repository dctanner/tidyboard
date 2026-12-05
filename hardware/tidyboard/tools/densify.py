"""Native post-process on d2847e3 joined board. Work on an independent checkout.
Only low-cost interfaces are stretched; device pad groups keep their geometry.
"""
import argparse,hashlib
from pathlib import Path
import pcbnew as k

def vec(x,y):return k.VECTOR2I(round(x*1e6),round(y*1e6))
# Frozen winning pilot. Re-run the native and plotted gates on any alteration.
DX,DY,FX,FY=-18,0,-6,4
def delta(p):
    x,y=(a/1e6 for a in p)
    if 222<x<245 and y<143:return vec(-4,0)
    if x>=255 and y>=200:return vec(DX,-26)
    if (x,y) in [(176,194),(181.08,194)]:return vec(1.7,2.5)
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

LIFT,RIGHT=5,3
def lift(p,n=''):
    x,y=(a/1e6 for a in p)
    if n=='/battery/CHARGE_BAT' and (x,y)==(169.737501,175.2375):return vec(3.3,-5.1)
    if n.startswith('/battery/'):return vec(0,0)
    if n=='+12V_SERVO' and 138.8<x<140.2 and 137.7<y<139.1:return vec(0,-LIFT)
    if 136.15<y<174.9 and x<=160.9:return vec(RIGHT,-LIFT)
    if y>=174.9 and x<174:return vec(RIGHT,-LIFT)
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

def run(src,dst,packed=False):
    src,dst=Path(src),Path(dst)
    assert src.resolve()!=dst.resolve() and src.with_suffix('.kicad_pro').is_file()
    assert hashlib.sha256(src.read_bytes()).hexdigest()==('09377850a92975ce88c9984c65c653c8288bc625ca8de2f8a652eb10bf9de452' if packed else 'e656a7641136cfeb9025fd981d568a6fb7998ae7cdbdfac5dbbdd6bee0d2f675')
    # Apply only densification west of the independently routed protection/charger seam.
    move=lambda p: (vec(1.7,2.5) if tuple(p) in [(176000000,194000000),(181080000,194000000)] else vec(0,0)) if packed else delta(p)
    b=k.LoadBoard(str(src));codes={p.GetNetname():p.GetNetCode() for p in b.GetPads()}
    for f in b.GetFootprints():
        if not packed and f.GetReference()=='J201':f.Rotate(f.GetPosition(),k.EDA_ANGLE(90,k.DEGREES_T))
        p=f.GetPosition();f.Move(move(p)+lift(p,'+12V_SERVO' if f.GetReference()=='TP512' else ''))
    tracks=list(b.GetTracks())
    for t in tracks:
        a,c=t.GetStart(),t.GetEnd();n=t.GetNetname()
        if not packed and n=='/battery/RAW_NEG' and t.GetLayer()==k.F_Cu and max(a.y,c.y)>=190e6 and min(a.x,c.x)>240e6:
            b.Remove(t);t.thisown=False;continue
        if not packed and t.GetLayer()==k.In2_Cu and a.x>222e6 and max(a.y,c.y)<161e6 and (n in ('GND','/battery/TS_BMS') or n=='/battery/RAW_NEG' and max(a.x,c.x)<236e6):
            b.Remove(t);t.thisown=False;continue
        a,c=t.GetStart(),t.GetEnd();d,e=move(a)+lift(a,n),move(c)+lift(c,n)
        if d==e:t.Move(d)
        else:
            assert t.GetClass()=='PCB_TRACK';t.SetStart(a+d);t.SetEnd(c+e)
    # J203 is a low-current probe/thermistor socket. Re-land its three
    # severed branches to their original BMS vias, never to a remote return.
    import uuid
    for net,start,end,layer in [] if packed else [('/battery/RAW_NEG',(243,191),(244,186.9625),k.F_Cu),('GND',(232,138),(235.175,158),k.In4_Cu),('/battery/TS_BMS',(230,138),(233.175,153),k.In1_Cu),('/battery/RAW_NEG',(228,138),(235.175,155),k.In4_Cu)]:
        a=vec(*start);c=vec(*end);a+=delta(a);c+=delta(c);width=3500000 if layer==k.F_Cu else 250000
        pts=[a,c] if layer==k.F_Cu else find_path(b,a,c,layer,codes[net],width)
        for i,(p,q) in enumerate(zip(pts,pts[1:])):
            t=k.PCB_TRACK(b);t.SetLayer(layer);t.SetNetCode(codes[net]);t.SetWidth(width);t.SetStart(p);t.SetEnd(q);t.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,f'densify:{layer}:{net}:{i}'))));b.Add(t)
    reprobe={'bbb850d6-3112-5e02-9b2e-67205c33a953','aa46d0f9-5e92-4af5-892b-a6b944e26783','a981eccd-9332-5b8f-98e5-ff6eb8c3d263','55d77a6b-2c42-57ab-ae74-99653874cb63','d11aa470-42c0-50a8-9b85-136332629f02','23cb9818-10e0-5230-b507-4d073e7e60d7','20773f32-58f0-53c7-a46d-0f884a97110c','4531df2d-13ea-52e6-b6bd-c0f1357329a6'}
    for t in tracks:
        key=t.m_Uuid.AsString()
        if key not in reprobe:continue
        a,c=(k.VECTOR2I(*p) for p in (t.GetStart(),t.GetEnd()))
        bends={'bbb8':[(141.3,135.3),(137,137)],'aa46':[(182.4,186.5)],'a981':[(178.5,186)],'4531':[(168,160.8),(171,150.8)],'55d7':[(170,147)],'d11a':[(123,145),(114.672,156)],'23cb':[(145.4,129.262),(139,130.4),(136,132.0)],'2077':[(145.4,130.142),(140,131.1)]}
        pts=[a,*[vec(p[0]+(RIGHT if p[1]>=145 and p[0]<162 else 0),p[1]) for p in bends[key[:4]]],c];t.SetEnd(pts[1]);
        for i,(p,q) in enumerate(zip(pts[1:],pts[2:])):
            u=t.Duplicate();u.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,f'densify:{key}:{i}'))));u.SetStart(p);u.SetEnd(q);b.Add(u)
    drawings=list(b.GetDrawings())
    for s in drawings:
        if s.GetLayer()==k.Edge_Cuts:
            a,c=s.GetStart(),s.GetEnd()
            if a==vec(174.5,207.35) or a==vec(174.5,210.25 if packed else 213.5):
                b.Remove(s);s.thisown=False;continue
            if c==vec(174.5,207.35):c=vec(113.5,213.5)
            def edge(p):
                x,y=(v/1e6 for v in p)
                if packed:return vec(x+RIGHT if x==113.5 else x,207.35 if y>=207.35 else y)
                return vec(263+DX if x==263 else x+RIGHT if x==113.5 else x,205.8 if y>=207.35 else 130+min(0,DY) if x>=208.5 and y==130 else y)
            s.SetStart(edge(a));s.SetEnd(edge(c))
        else:
            p=s.GetPosition();s.Move(move(p)+lift(p))
            if not packed and s.GetClass()=='PCB_TEXT' and s.GetText().startswith('J401 CHG'):s.Move(vec(-1,-.8))
    for z in b.Zones():
        poly=z.Outline();assert poly.OutlineCount()==1
        bb=z.GetBoundingBox()
        if bb.GetLeft()<174e6 and bb.GetTop()>135.1e6 and bb.GetRight()<175e6:
            z.Move(vec(RIGHT,-LIFT));continue
        for i,p in enumerate(list(poly.COutline(0).CPoints())):
            if not packed and p.x>=260e6:poly.SetVertex(i,p+vec(DX,min(0,DY) if p.y<=130e6 else 0))
    b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(dst),b)
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('src',type=Path);ap.add_argument('dst',type=Path);ap.add_argument('--packed',action='store_true');a=ap.parse_args();run(a.src,a.dst,a.packed)
