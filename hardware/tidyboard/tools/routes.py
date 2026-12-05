"""Join the seven routed projects; never join pre- and post-disconnect rails."""
import math,uuid
import pcbnew as k
from clearance import Index,pt,layers

def join(b):
    ix=Index(b);F,B,L3,L4=k.F_Cu,k.B_Cu,k.In2_Cu,k.In3_Cu
    def pad(r,i=1):return b.FindFootprintByReference(r).FindPadByNumber(str(i))
    def xy(p):return p.GetPosition().x/1e6,p.GetPosition().y/1e6
    def point(r,i=1):return xy(pad(r,i))
    def add(t,key,n):
        t.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'tidyboard/preserved/v1/'+str(key)))));t.SetNetCode(b.FindNet(n).GetNetCode());b.Add(t);ix.insert(t)
    def line(n,l,w,*path):
        for a,c in zip(path,path[1:]):
            if pt(a)==pt(c):continue
            t=k.PCB_TRACK(b);t.SetStart(pt(a));t.SetEnd(pt(c));t.SetLayer(l);t.SetWidth(k.FromMM(w));add(t,(n,l,a,c),n)
    def vp(n,p,d=.60,h=.3):
        t=k.PCB_VIA(b);t.SetPosition(pt(p));t.SetViaType(k.VIATYPE_THROUGH);t.SetWidth(k.FromMM(d));t.SetDrill(k.FromMM(h));add(t,(n,'via',p),n)
    def path(n,l,w,a,c,step=.5):
        print(n,l,w,a,c,flush=True);line(n,l,w,*ix.path(n,l,w,a,c,step,16))
    def escape(r,i=1):
        p=pad(r,i);n=p.GetNetname();s=xy(p);l=p.GetParentFootprint().GetLayer();dr=(0,-1 if r=='CN1' and int(i)<51 else 1)
        points=ix.viapos(n,s,l,dr,.6,.20,r=5,minimum=.7 if r=='CN1' else 0);line(n,l,.20,*points);vp(n,points[-1]);return points[-1]
    def field(r,n):
        p=point(r);existing=[xy(t) for t in b.GetTracks() if isinstance(t,k.PCB_VIA) and t.GetNetname()==n and math.dist(p,xy(t))<1.45]
        if len(existing)>=4:return
        for dx in (-.65,.65):
            for dy in (-.65,.65):
                q=(p[0]+dx,p[1]+dy)
                if all(ix.clear(n,l,.70,q,q) for l in layers) and all((x-q[0])**2+(y-q[1])**2>(r+.45)**2 for x,y,r in ix.holes):vp(n,q,.70,.35)
    field('TP500','+PACK_RUN')
    for r in ('TP803','TP804'):
        n=pad(r).GetNetname();p=point(r)
        assert all(ix.clear(n,l,.70,p,p) for l in layers),(r,p)
        vp(n,p,.70,.35)
    def trunk(n,ra,rb,w,preference):
        a=point(*ra.split('.'));c=point(*rb.split('.'))
        for l in preference:
            try:path(n,l,w,a,c);return
            except ValueError:continue
        raise RuntimeError(('unroutable trunk',n,ra,rb))
    trunk('+PACK_PROTECTED','J301','TP900',4.6,(B,F,L3,L4));trunk('+PACK_RUN','TP902','TP500',3.6,(B,F,L3,L4));trunk('+PACK_RUN','TP902','TP510',3.1,(F,B,L4,L3));trunk('+12V_SERVO','TP512','TP903',2.1,(B,F,L3,L4));trunk('SERVO_12V_SW','TP904','J800.2',2.1,(B,F,L3,L4));trunk('GND','TP901','J800.1',2.4,(B,F,L3,L4));trunk('SERVO_12V_SW','TP904','TP803',.55,(B,F,L3,L4))
    # Deliberate independent L3 branch, with copper fan-in to *every* field
    # barrel at TP500. Do not assume equal current in the parallel routes.
    path('+PACK_RUN',L3,2.2,point('TP500'),point('TP902'))
    for ref in ('TP500','TP902'):
        p=point(ref)
        for t in list(b.GetTracks()):
            if isinstance(t,k.PCB_VIA) and t.GetNetname()=='+PACK_RUN' and math.dist(p,xy(t))<1.1:
                assert ix.clear('+PACK_RUN',L3,.55,p,xy(t));line('+PACK_RUN',L3,.55,p,xy(t))
    # Source block was designed for thicker copper. Add an independent 6-mm
    # outer-layer return, AFTER the low-side disconnect only. Launch narrow at
    # the protected Q202 source lead to clear the adjacent common-drain lead.
    a=point('Q202',3);q=(a[0]-2,a[1]+1)
    path('GND',F,2.2,a,q,.2);path('GND',F,6.0,q,point('J301',2),.75)
    # Positive feed alone is not a loop. Provide actual width-controlled return
    # branches in parallel with the full-board planes. Use the real plated J301.2.
    for ra,rb,width in [('TP901','TP501',3.6),('TP901','TP511',3.1)]:trunk('GND',ra,rb,width,(F,B,L3,L4))
    for layer in (F,B,L3,L4):
        try:path('GND',layer,4.6,point('J301',2),point('TP901'));break
        except ValueError:continue
    else:raise RuntimeError('No full-width return accessible from J301.2')
    # Preserve a copper path through the bridge even when subsequent GPIO joins
    # would have sliced an inner pour into islands. The landing is intentionally
    # beyond the dense CN1 escapes, within the native +5V distribution zone.
    path('+5V',L4,3.0,point('TP502'),(140.7,130.0),.25)
    path('+5V',L4,1.05,(140.7,130.0),(140.742,127.881),.15)
    # Direct 1-oz feed from the bottom-side 5V regulator output to the existing
    # three plated CN1 supply contacts. Independent of the 15.2-um inner pour.
    path('+5V',B,3.6,point('TP502'),(140.7,130.0),.25)
    path('+5V',B,1.5,(140.7,130.0),(140.742,127.881),.15)
    # Existing B power zone connects the CN1 supply pins here; never force a
    # lateral strap across the preserved, tightly pitched connector escape.
    # The broad L4 polygon runs directly across TP502's own plated array to the carrier +5V island.
    def logic(n,a,c):
        for l in (L3,L4,B,F):
            try:path(n,l,.24,a,c);return
            except ValueError:continue
        raise RuntimeError(('unroutable logic',n,a,c))
    logic('/servo/SERVO_DATA',point('J800',3),escape('R802',2))
    for i,tp in ((77,'TP905'),(23,'TP906'),(73,'TP801'),(75,'TP802')):logic(pad('CN1',i).GetNetname(),escape('CN1',i),escape(tp))
    a=escape('TP907');logic('+3V3',(140.672,124.939),a);logic('+3V3',a,escape('TP800'));logic('+3V3',(151.016,122.954),escape('TP601'))
    # Relocate the retained fan header to the USB extension to release a
    # conventional through-via escape for CN2.95. Reconnect the same four fan pins.
    a=point('CN2',95);q=(154.929,93.7265);line('VBUS_EN',B,.18,a,q);vp('VBUS_EN',q,.45,.20)
    for i,n,end in [(1,'+5V',(155.72,93.95)),(2,'FAN_PWM',(154.826,94.5555)),(4,'TACHO',(152.37,94.2965))]:
        a=point('J102',i)
        try:path(n,F,.20,a,end,.12)
        except ValueError:
            s=escape('J102',i)
            if n=='+5V':continue
            pts=ix.viapos(n,end,F,(0,1),.55,.20,r=5);line(n,F,.20,*pts);vp(n,pts[-1],.55,.30);logic(n,s,pts[-1])
    for i in (3,5,6):escape('J102',i)
    path('+5V',L4,.9,(170.5,85.938),(169,91.3),.22)
    a=point('R601',1);p=ix.viapos('+5V',a,B,(0,-1),.55,.20);line('+5V',B,.20,*p);vp('+5V',p[-1],.55,.30)
    escape('C53',2);a=escape('C53',1);q=escape('U12',6);path('H1_VBUS',L3,.64,a,q,.22)
    # Non-release search mode uses KiCad's unordered connected-island choices.
    # Default reproducibly restores only the frozen, input-bound control joins.
    import os
    if os.environ.get('TIDYBOARD_SEARCH_OVERLAY')=='1':
        from overlay import repair
        repair(b,ix,line,vp)
    elif os.environ.get('TIDYBOARD_STOP_BEFORE_OVERLAY')!='1':
        from compact_overlay import replay
        replay(b,ix)
