"""Bare single-path DC screen on retained power subcells. No filled zone,
parallel-branch, semiconductor, switch, connector or thermal credit. Endpoints
inside an actual pad attach to its electrode; an electrode is ideal except for
its extracted PTH barrel. No credit for cross-layer transfer through SMD pads.
"""
import collections,math,heapq
from compose import k

def measure(b,rho):
 ls=[k.F_Cu,k.In1_Cu,k.In2_Cu,k.In3_Cu,k.In4_Cu,k.B_Cu];th=[.035,.0152,.0152,.0152,.0152,.035];# layer midplanes: board-specific physical build
 die=[.0994,.55,.1088,.55,.0994];z=[sum(th[:i])+sum(die[:i])+t/2 for i,t in enumerate(th)];out=[];nets={}
 for ra,ia,rb,ib in [('J201','2','F201','1'),('F201','2','K301','11'),('K301','12','Q301','3'),('Q301','2','J301','1'),('J301','2','Q202','3'),('Q202','2','Q201','2'),('Q201','3','R201','2'),('R201','1','J201','1'),('TP900','1','Q900','3'),('Q900','2','TP902','1'),('TP500','1','F500','1'),('F500','2','U500','2'),('U500','3','TP501','1'),('U500','4','TP502','1'),('TP510','1','U510','7'),('U510','9','TP511','1'),('TP512','1','R510','2'),('TP903','1','U905','5'),('U905','6','TP904','1')]:
    get=lambda r,p:b.FindFootprintByReference(r).FindPadByNumber(p);n=get(ra,ia).GetNetname();assert n==get(rb,ib).GetNetname()
    if n not in nets:
        A=collections.defaultdict(list);pads=collections.defaultdict(list);nodes=[set() for l in ls]
        def edge(a,c,r):A[a].append((c,r));A[c].append((a,r))
        def barrel(d,levels,keys):
            # 20um illustrative plated wall; nominal bore and no current crowding.
            area=math.pi*((d/2+.02)**2-(d/2)**2)
            for i,j in zip(levels,levels[1:]):edge(keys[i],keys[j],rho*abs(z[j]-z[i])/area)
        for t in b.GetTracks():
            if t.GetNetname()!=n:continue
            if isinstance(t,k.PCB_VIA):
                x,y=t.GetPosition();v=[(i,x,y) for i in range(6)];barrel(t.GetDrillValue()/1e6,list(range(6)),v)
                for i,u in enumerate(v):nodes[i].add(u)
            else:
                li=ls.index(t.GetLayer());a=(li,*t.GetStart());c=(li,*t.GetEnd());edge(a,c,rho*t.GetLength()/1e6/(t.GetWidth()/1e6*th[li]));nodes[li].update((a,c))
        for f in b.GetFootprints():
            for p in f.Pads():
                if not p.GetNumber() or p.GetNetname()!=n:continue
                keys={};levels=[]
                for i,l in enumerate(ls):
                    if not p.IsOnLayer(l):continue
                    key=(7+i,p.m_Uuid.AsString());shape=p.GetEffectiveShape(l);levels.append(i);keys[i]=key;pads[f.GetReference(),p.GetNumber()].append(key)
                    for v in nodes[i]:
                        if shape.Collide(k.VECTOR2I(v[1],v[2]),0):edge(key,v,0.)
                if len(levels)>1:barrel(min(p.GetDrillSize())/1e6,levels,keys)
        nets[n]=A,pads
    A,pads=nets[n];seen=set();todo=[(0.,u) for u in pads[ra,ia]];heapq.heapify(todo);d=None
    while todo:
        r,u=heapq.heappop(todo)
        if u in seen:continue
        if u in pads[rb,ib]:d=round(r,4);break
        seen.add(u)
        for v,c in A[u]:
            if v not in seen:heapq.heappush(todo,(r+c,v))
    out.append(dict(start=ra+'.'+ia,end=rb+'.'+ib,net=n,single_path_R80_mohm=d,model='centerlines' if d is not None else 'zone or non-endpoint geometry required; not estimated'))
 return out
