"""Small deterministic obstacle index for the bounded integration corridors, in mm.
Checks plated geometry and all six copper layers before allocating through vias.
Zones are refilled by KiCad after routing; saved artwork is checked by native DRC.
"""
import math,heapq,collections
import pcbnew as k
layers=(0,4,6,8,10,2)
def pt(a):return k.VECTOR2I(round(a[0]*1e6),round(a[1]*1e6))
def box(x,y,X,Y):
    for i in range(math.floor(x/4),math.floor(X/4)+1):
        for j in range(math.floor(y/4),math.floor(Y/4)+1):yield i,j
class Index:
    def __init__(self,b):
        self.b=b;self.tiles=collections.defaultdict(list);self.holes=[]
        for t in [*b.GetTracks(),*b.GetPads()]:self.insert(t)
        for t in b.GetDrawings():
            if t.GetLayer()!=k.Edge_Cuts:continue
            shape=k.SHAPE_SEGMENT(t.GetStart(),t.GetEnd(),640000);bb=shape.BBox()
            for i,j in box(bb.GetLeft()/1e6,bb.GetTop()/1e6,bb.GetRight()/1e6,bb.GetBottom()/1e6):
                for l in layers:self.tiles[l,i,j].append(('__edge__',shape))
    def insert(self,t):
        drill=t.GetDrillValue() if isinstance(t,k.PCB_VIA) else (max(t.GetDrillSize().x,t.GetDrillSize().y) if isinstance(t,k.PAD) else 0)
        if drill:
            p=t.GetPosition();self.holes.append((p.x/1e6,p.y/1e6,drill/2e6))
        for l in layers:
            if not t.IsOnLayer(l):continue
            s=t.GetEffectiveShape(l);r=s.BBox();key=(t.GetNetname(),s)
            for i,j in box(r.GetLeft()/1e6,r.GetTop()/1e6,r.GetRight()/1e6,r.GetBottom()/1e6):self.tiles[l,i,j].append(key)
    def clear(self,n,l,w,a,c,gap=.1999):
        s=k.SHAPE_SEGMENT(pt(a),pt(c),int(w*1e6));m=gap+w/2+.001;seen=set()
        if isinstance(n,str):n=(n,)
        for i,j in box(min(a[0],c[0])-m,min(a[1],c[1])-m,max(a[0],c[0])+m,max(a[1],c[1])+m):
            for v,shape in self.tiles[l,i,j]:
                if v in n or id(shape) in seen:continue
                seen.add(id(shape))
                if s.Collide(shape,round(gap*1e6)):return False
        return True
    def viapos(self,n,start,on,prefer=(0,1),d=.56,w=.18,r=4,minimum=0):
        px,py=prefer;dirs=[]
        for i in range(-int(r*5),int(r*5)+1):
            for j in range(-int(r*5),int(r*5)+1):
                x=i/5;y=j/5;dist=math.hypot(x,y);cost=dist+.5*(dist-x*px-y*py);dirs.append((cost,i,j))
        bent=[]
        for _,i,j in sorted(dirs):
            if math.hypot(i,j)/5 < minimum:continue
            q=round(start[0]+i/5,6),round(start[1]+j/5,6)
            if any((x-q[0])**2+(y-q[1])**2<(r+.405)**2 for x,y,r in self.holes) or not all(self.clear(n,l,d,q,q) for l in layers):continue
            if self.clear(n,on,w,start,q):return [start,q]
            bent.append(q)
        for q in bent[:50]:
            try:return self.path(n,on,w,start,q,.10,2.0)
            except ValueError:continue
        raise ValueError(('no via escape',n,start))
    def path(self,n,l,w,a,b,step=.35,margin=5):
        def free(A,B):return self.clear(n,l,w,A,B)
        if free(a,b):return [a,b]
        # Octilinear seed graph, smooth using native line-of-sight checks; start/end never quantized.
        goal=(round((b[0]-a[0])/step),round((b[1]-a[1])/step));todo=[(0,0,(0,0))];prev={};cost={(0,0):0};done=set()
        def xy(v):return round(a[0]+v[0]*step,6),round(a[1]+v[1]*step,6)
        while todo:
            _,c,v=heapq.heappop(todo)
            if v in done:continue
            done.add(v);src=xy(v)
            if math.dist(src,b)<step*4 and free(src,b):break
            for i,j in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
                z=v[0]+i,v[1]+j
                if z in done or any(not min(0,g)-margin/step<=h<=max(0,g)+margin/step for g,h in zip(goal,z)):continue
                nc=c+math.hypot(i,j);dst=xy(z)
                if nc>=cost.get(z,1e12) or not free(src,dst):continue
                cost[z]=nc;prev[z]=v;heapq.heappush(todo,(nc+math.dist(z,goal),nc,z))
        else:raise ValueError(('no path',n,l,w,a,b))
        pts=[b,xy(v)]
        while v in prev:v=prev[v];pts.append(xy(v))
        pts.reverse();out=[pts[0]];i=0
        while i<len(pts)-1:
            i=next(j for j in range(len(pts)-1,i,-1) if free(out[-1],pts[j]));out.append(pts[i])
        return out
