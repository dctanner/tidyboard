"""Integration copper (mm), safe-open with respect to both guard boundaries."""
import math,uuid
import pcbnew as k
from clearance import Index,pt,layers

def join(b):
    ix=Index(b);top,bot,sig=k.F_Cu,k.B_Cu,k.In2_Cu
    def pad(r,p=1):return b.FindFootprintByReference(r).FindPadByNumber(str(p))
    def pin(r,p=1):
        v=pad(r,p).GetPosition();return v.x/1e6,v.y/1e6
    def add(t,key,n):
        t.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'tidyboard/interconnect/'+str(key)))));t.SetNetCode(b.FindNet(n).GetNetCode());b.Add(t);ix.insert(t)
    def line(n,l,w,*path):
        for a,c in zip(path,path[1:]):
            if pt(a)==pt(c):continue
            t=k.PCB_TRACK(b);t.SetStart(pt(a));t.SetEnd(pt(c));t.SetLayer(l);t.SetWidth(k.FromMM(w));add(t,(n,l,a,c),n)
    def path(n,l,w,a,c,step=.32):line(n,l,w,*ix.path(n,l,w,a,c,step))
    def via(n,p,d=.56,h=.3):
        t=k.PCB_VIA(b);t.SetPosition(pt(p));t.SetViaType(k.VIATYPE_THROUGH);t.SetWidth(k.FromMM(d));t.SetDrill(k.FromMM(h));add(t,(n,'via',p),n)
    def escape(r,i=1,direction=(0,1),w=.18):
        n=pad(r,i).GetNetname();a=pin(r,i);l=pad(r,i).GetParentFootprint().GetLayer();q=ix.viapos(n,a,l,direction,.56,w,minimum=0.80 if r in ('CN1','CN2') else 0);line(n,l,w,*q);via(n,q[-1]);return q[-1]
    # Converter inputs are post-guard. A protected battery output may NEVER attach to this segment directly.
    n='+PACK_RUN';a=pin('TP500');c=pin('TP510')
    for p in (a,c):
        # TP510 already contains four plated current vias in its local section.
        for dx in (() if p==c else (-.75,.75)):
            for dy in (-.75,.75):
                q=(p[0]+dx,p[1]+dy);assert all(ix.clear(n,l,.9,q,q) for l in layers),(n,q);via(n,q,.9,.45)
        line(n,sig,2.8,(p[0]-.75,p[1]),(p[0]+.75,p[1]))
    path(n,sig,3.2,a,c)
    # 5 V board spine is the L4 zone plus the local output polygons. Fan separately to all six fingers.
    for i in range(57,63):escape('CN1',i,(0,1),.20)
    # Mill short, coupled L3 trunks and use actual pad geometry to choose the fanout vias. L2 is reference.
    def offset(path,s):
        norm=[(dy/d,-dx/d) for (x,y),(X,Y) in zip(path,path[1:]) for dx,dy in [(X-x,Y-y)] for d in [math.hypot(dx,dy)]];out=[]
        for i,(x,y) in enumerate(path):
            u=norm[max(0,i-1)];v=norm[min(i,len(norm)-1)];d=1+u[0]*v[0]+u[1]*v[1];out.append((round(x+s*(u[0]+v[0])/d,6),round(y+s*(u[1]+v[1])/d,6)))
        return out
    for host,start,end,order in [(0,(68.213,57.3),(78.7,51.0),[(17,'P','TP530'),(18,'N','TP531')]),(1,(61.2,59.6),(55,50.95),[(69,'P','TP540'),(68,'N','TP541')])]:
        terms={}
        for i,s,tp in order:
            n=f'USB3{host}_D_{s}';terms[n]=escape('CN2',i,(0,-1 if host==0 else 1)),escape(tp)
        names=list(terms);spine=ix.path(names,sig,.64,start,end,.23);ends={}
        for j,n in enumerate(names):
            trace=offset(spine,-.21 if j==0 else .21);line(n,sig,.18,*trace);ends[n]=trace[0],trace[-1]
        for n,(a,c) in terms.items():
            path(n,sig,.18,a,ends[n][0],.14);path(n,sig,.18,ends[n][1],c,.16)
    n='VBUS_EN';a=escape('CN2',95);c=escape('TP552');path(n,k.In3_Cu,.2,a,c)
    a=escape('CN1',39,(0,-1));c=escape('CN1',42,(0,-1));d=escape('CN1',43,(0,-1));e=escape('TP800');path('+3V3',sig,.28,a,c);path('+3V3',sig,.28,c,d);path('+3V3',sig,.32,a,e)
    for i,tp in ((73,'TP801'),(75,'TP802')):
        a=escape('CN1',i);c=escape(tp);path(pad('CN1',i).GetNetname(),sig,.2,a,c)
    for ref,i,dr in [('CN2',16,-1),('CN2',67,1),('CN1',71,1),('CN1',65,1)]:
        if pad(ref,i).GetNetname()=='GND':escape(ref,i,(0,dr))
