"""Bounded single-net four-signal-layer A* (never route along reference planes)."""
import heapq,math
from shapely import Point,LineString,union_all,prepare

def route(planes,allplanes,metal,start,end,first,w,via,step=.4):
    obstacles={l:metal[l].buffer(w/2+.22) for l in planes}
    for g in obstacles.values():prepare(g)
    barrel=union_all(list(metal.values())).buffer(via/2+.24);prepare(barrel)
    base=lambda p:(round(p[0]/step),round(p[1]/step)); xy=lambda q:(q[0]*step,q[1]*step)
    def line(a,b):return LineString([a,b]) if a!=b else Point(a)
    def legal(a,b,l):return not obstacles[l].intersects(line(a,b))
    def dist(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
    cost={};parent={};queue=[];src=base(start);exp=0
    def add(s,c,p):
        if c+1e-6<cost.get(s,1e99):cost[s]=c;parent[s]=p;heapq.heappush(queue,(c+dist(xy(s),end),c,s))
    for i in range(-2,3):
        for j in range(-2,3):
            s=(src[0]+i,src[1]+j,first)
            if legal(start,xy(s),first):add(s,dist(start,xy(s)),None)
    while queue:
        _,c,s=heapq.heappop(queue)
        if cost[s]!=c:continue
        x,y,l=s;p=xy(s);exp+=1
        if dist(p,end)<5 and legal(p,end,l):
            seq=[];q=s
            while q is not None:seq.append((xy(q),q[2]));q=parent[q]
            seq=[(start,first)]+seq[::-1]+[(end,l)];vias=[];parts=[];a=0
            while a<len(seq):
                j=a+1
                while j<len(seq) and seq[j][1]==seq[a][1]:j+=1
                points=[v[0] for v in seq[a:j]]; ll=seq[a][1];clean=[points[0]];i=0
                while i<len(points)-1:
                    i=next(n for n in range(len(points)-1,i,-1) if legal(clean[-1],points[n],ll));clean.append(points[i])
                if len(clean)>1:parts.append((ll,clean))
                if j<len(seq):vias.append(points[-1])
                a=j
            return parts,vias,exp
        for i,j in ((1,0),(0,1),(-1,0),(0,-1),(1,1),(1,-1),(-1,-1),(-1,1)):
            q=(x+i,y+j,l);z=xy(q);cc=c+step*math.hypot(i,j)
            if 142<z[0]<176 and 147<z[1]<187 and cc+1e-6<cost.get(q,1e99) and legal(p,z,l):add(q,cc,s)
        if not barrel.intersects(Point(p)):
            for ll in planes:
                if ll!=l:add((x,y,ll),c+4.0,s)
    return [],[],exp
