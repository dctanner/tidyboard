"""Re-escape low-speed USB overlay nets around the preserved dense carrier. No high-speed route is autorouted."""
import math
import pcbnew as k
from clearance import pt

def repair(b,ix,line,vp):
    for name in ('VBUS_EN','SS_MODE','SS_VBUS_GATE','SS_ATT_N','+3V3','GND'):
        b.BuildConnectivity();con=b.GetConnectivity();groups={};members={}
        for f in b.GetFootprints():
            for p in f.Pads():
                if p.GetNetname()!=name:continue
                key=min([u.m_Uuid.AsString() for u in con.GetConnectedItems(p) if u.GetClass()=='PAD'] or [p.m_Uuid.AsString()]);groups.setdefault(key,[]).append(p)
        if name=='GND':# Before zone fill, attach only the moved/new pads; the main return plane is continuous.
            todo=[b.FindFootprintByReference(r).FindPadByNumber(i) for r,i in [('R605','2'),('Q602','2'),('C601','2')]]
            for p in todo:
                a=tuple(v/1e6 for v in p.GetPosition());l=p.GetParentFootprint().GetLayer();pts=ix.viapos(name,a,l,(0,1),.55,.2,r=4);line(name,l,.2,*pts);vp(name,pts[-1],.55,.30)
            continue
        if len(groups)<2:continue
        # Reuse existing through vias as branch points where present, do not add gratuitous pad stubs.
        tips=[]
        for key,ps in groups.items():
            vi=[t for t in con.GetConnectedItems(ps[0]) if t.GetClass()=='PCB_VIA'];ff=lambda t:tuple(v/1e6 for v in t.GetPosition())
            if vi:tips.append(ff(vi[0]));continue
            for p in sorted(ps,key=lambda p:-p.GetSize().x*p.GetSize().y):
                a=ff(p);l=p.GetParentFootprint().GetLayer()
                try:pts=ix.viapos(name,a,l,(0,1),.55,.20,r=4);line(name,l,.20,*pts);vp(name,pts[-1],.55,.3);tips.append(pts[-1]);break
                except ValueError:continue
            else:print('BLOCKED: no obstacle-free standard via escape:',name,[(p.GetParentFootprint().GetReference(),p.GetNumber()) for p in ps],flush=True)
        if not tips:continue
        tree=[tips.pop()]
        while tips:
            routes=sorted((math.dist(a,c),a,c) for a in tree for c in tips);found=False
            for _,a,c in routes:
                for l in (k.In2_Cu,k.In3_Cu,k.B_Cu,k.F_Cu):
                    try:pts=ix.path(name,l,.20,a,c,.23,6);line(name,l,.20,*pts);tree.append(c);tips.remove(c);found=True;break
                    except ValueError:continue
                if found:break
            if not found:print('BLOCKED: no clear overlay route',name,tips,flush=True);break
