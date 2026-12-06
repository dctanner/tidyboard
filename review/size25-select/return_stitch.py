"""Bounded additional repair: fan minor *physical* GND islands to copper on the two actual reference layers. No in-pad drills, editable circuits/stack, or claimed thermal/current capacity."""
import json, math, sys, uuid, hashlib
from pathlib import Path
import pcbnew as k
from shapely import Point, Polygon
D=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(D/'manufacturing/size25-eight-functional'))
from build import Index, V, xy, N
board, report=map(Path, sys.argv[1:]); assert not report.exists() and not board.resolve().is_relative_to(D)
b=k.LoadBoard(str(board)); layers=list(b.GetEnabledLayers().CuStack()); assert len(layers)==8
rect=b.GetBoardEdgesBoundingBox(); assert abs(rect.GetWidth()/1e6-82)<.11 and abs(rect.GetHeight()/1e6-86)<.11
ix=Index(layers); holes=[]; lands=[]; keept=[]; keepv=[]; zones={}
for z in b.Zones():
    if not z.GetIsRuleArea():
        if z.GetNetname()=='GND' and z.GetLayer() in (layers[1],layers[6]): zones.setdefault(z.GetLayer(),[]).append(z)
        continue
    for i in range(z.Outline().OutlineCount()):
        loop=z.Outline().Outline(i); p=Polygon([xy(loop.CPoint(j)) for j in range(loop.PointCount())]).buffer(0)
        if z.GetDoNotAllowVias():keepv.append(p)
        if z.GetDoNotAllowTracks():keept.append((z.GetLayerSet(),p))
for t in [*b.GetPads(),*b.GetTracks()]:
    ix.insert(t,None)
    if isinstance(t,k.PAD):
        lands.extend(t.GetEffectiveShape(l) for l in (layers[0],layers[-1]) if t.IsOnLayer(l))
        if t.GetDrillSize().x:holes.append(t.GetEffectiveHoleShape())
    if isinstance(t,k.PCB_VIA): holes.append(k.SHAPE_CIRCLE(t.GetPosition(),t.GetDrillValue()//2))
conn=b.GetConnectivity(); b.BuildConnectivity(); seen=set(); gs=[]
for p in b.GetPads():
    if p.GetNetname()!='GND' or N(p) in seen:continue
    ts=list(conn.GetConnectedItems(p)); seen.update(N(t) for t in ts); gs.append(ts)
main,*small=sorted(gs,key=len,reverse=True); assert len(small)>1 and set(zones)=={layers[1],layers[6]}

def clear(sh,l):
    for key in ix.keys(sh,l,.21):
        for n,_,g in ix.tab[key]:
            if n!='GND' and k.SHAPE.Collide(sh,g,209999):return False
    return True

def choose(ts):
    anchors=[]
    for t in ts:
        if t.GetLayer() not in (layers[0],layers[-1]): continue
        if t.GetClass()=='PAD':anchors.append((1,t.GetLayer(),xy(t.GetPosition())))
        elif t.GetClass()=='PCB_TRACK':
            a=xy(t.GetStart());c=xy(t.GetEnd());anchors.extend((0,t.GetLayer(),tuple(x+(y-x)*u for x,y in zip(a,c))) for u in (0,.25,.5,.75,1))
    for _,l,a in sorted(set(anchors)):
        for dr in (0,.6,.85,1.1,1.4,1.8,2.3,2.9):
            for ang in range(0,360,30 if dr else 360):
                q=tuple(round(v+dr*f(math.radians(ang)),6) for v,f in zip(a,(math.cos,math.sin))); pt=Point(q)
                if not (101.1<q[0]<180.9 and 101.1<q[1]<184.9) or any(p.distance(pt)<.54 for p in keepv):continue
                if not all(any(z.HitTestFilledArea(ll,V(q)) for z in zs) for ll,zs in zones.items()):continue
                disc=k.SHAPE_CIRCLE(V(q),300000);hole=k.SHAPE_CIRCLE(V(q),150000)
                if any(k.SHAPE.Collide(disc,s,10000) for s in lands) or any(k.SHAPE.Collide(hole,s,450000) for s in holes) or not all(clear(disc,ll) for ll in layers):continue
                if dr:
                    from shapely import LineString
                    if any(ls.Contains(l) and poly.distance(LineString([q,a]))<.41 for ls,poly in keept) or not clear(k.SHAPE_SEGMENT(V(a),V(q),400000),l):continue
                return l,a,q
added=[]; code=b.FindNet('GND').GetNetCode(); sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest(); start=sha(board)
for ts in small:
    cand=choose(ts)
    if not cand:continue
    l,a,q=cand; key=f'{l}{a}{q}'
    def add(t,name):t.SetNetCode(code); t.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'size25-selected/return/'+name+key)))); b.Add(t); ix.insert(t,None)
    if a!=q:
        t=k.PCB_TRACK(b); t.SetLayer(l);t.SetWidth(400000);t.SetStart(V(a));t.SetEnd(V(q));add(t,'track')
    v=k.PCB_VIA(b);v.SetViaType(k.VIATYPE_THROUGH);v.SetPosition(V(q));v.SetWidth(600000);v.SetDrill(300000);add(v,'via');holes.append(k.SHAPE_CIRCLE(V(q),150000));added.append([k.LayerName(l),a,q])
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(board),b);tag='\t(property "FabStack" "JLC08161H-3313")\n'; text=board.read_text();assert tag not in text;board.write_text(text.replace('\t(layers\n',tag+'\t(layers\n',1)); report.write_text(json.dumps(dict(source_sha256=start,board_sha256=sha(board),before_pad_bearing_GND_groups=len(gs),fanouts=added),indent=2)+'\n')
