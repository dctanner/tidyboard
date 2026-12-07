"""Two explicitly localized fixes on access variant: restore GND to EN across the old audio-only GPIO20 seam; relocate mute pull to a serviceable two-barrel site. Never remove inherited copper."""
import os,math,itertools,json,shapely.affinity as sa
from geometry import *
W=Path(os.environ['TMPDIR']).parent;A=Path(project);b=k.LoadBoard(str(A/'tidyboard.kicad_pcb'));base=k.LoadBoard('hardware/lowz-select/tidyboard.kicad_pcb');old={t.m_Uuid.AsString() for t in base.GetTracks()};F={f.GetReference():f for f in b.GetFootprints()};G=b.FindNet('GND');group=next((g for g in b.Groups() if g.GetName()=='Audio bounded repair 20000'),None)
if group is None:group=k.PCB_GROUP(b);group.SetName('Audio bounded repair 20000');b.Add(group)
v=(175.75,186.525);rm=[];tracks=list(b.GetTracks())
for t in tracks:
 if t.GetLayer()!=0 or t.GetNetname()!='GPIO20' or isinstance(t,k.PCB_VIA):continue
 if s.LineString([xy(t.GetStart()),xy(t.GetEnd())]).distance(s.Point(v))<.35+t.GetWidth()/2e6:
  assert t.m_Uuid.AsString() not in old;rm.append(t.m_Uuid.AsString());gp=t.GetParentGroup();gp.RemoveItem(t) if gp else None;b.Remove(t)
assert len(rm)==1;print('remove audio-only F GPIO20 segment',rm)
def barrel(p,net,w,d,name,fine):
 z=k.PCB_VIA(b);z.SetNet(net);z.SetViaType(k.VIATYPE_THROUGH);z.SetPosition(vec(p));z.SetWidth(round(w*1e6));z.SetDrill(round(d*1e6));z.SetUuid(k.KIID(uid(name)));b.Add(z);group.AddItem(z) if fine else None
barrel(v,G,.4,.2,'local OE GND',True);t=k.PCB_TRACK(b);t.SetNet(G);t.SetLayer(2);t.SetWidth(150000);t.SetStart(F['U1000'].FindPadByNumber('15').GetPosition());t.SetEnd(vec(v));t.SetUuid(k.KIID(uid('local OE GND stub')));b.Add(t);group.AddItem(t)
r=F['R1006'];r.SetPosition(vec((0,0)));r.SetOrientationDegrees(0);reg=s.box(163,164,186.15,193.4);o=copper(b,reg,True);xx=s.STRtree([g for l,gr in o.items() if l!='drill' for g,n in gr if not n.startswith('FILL:')]);dt=s.STRtree([g for g,n in o['drill']]);ct=s.STRtree([g for f in F.values() for g in polys(f.GetCourtyard(k.B_CrtYd))]);cc=s.union_all(list(polys(r.GetCourtyard(k.B_CrtYd))));pa=xy(r.FindPadByNumber('1').GetPosition());pb=xy(r.FindPadByNumber('2').GetPosition());new=None
for x,y in sorted(itertools.product(np.arange(165,185.7,.125),np.arange(170,192,.125)),key=lambda p:math.dist(p,(183,175))):
 cg=sa.translate(cc,x,y)
 if not reg.covers(cg) or len(ct.query(cg,predicate='dwithin',distance=.23)) or len(xx.query(cg,predicate='dwithin',distance=.09)):continue
 pp=[s.Point(x+t[0],y+t[1]) for t in [pa,pb]]
 if any(len(xx.query(p,predicate='dwithin',distance=.465)) or len(dt.query(p,predicate='dwithin',distance=.39)) for p in pp):continue
 r.SetPosition(vec((x,y)));new=(x,y);break
assert new;print('mute pull',new)
for p in r.Pads():barrel(xy(p.GetPosition()),p.GetNet(),.5,.25,'R1006-new'+p.GetNumber(),False)
k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(A/'tidyboard.kicad_pcb'),b)
