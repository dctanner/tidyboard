"""Late pad-local relief: relocate ONLY the completely unconnected AUD_TX idle pull; join it directly to existing passive audio metal, not through a fictitious net tie."""
from geometry import *
import os,math,shapely.affinity as sa,json,itertools
A=Path(project);W=Path(os.environ['TMPDIR']).parent;b=k.LoadBoard(str(A/'tidyboard.kicad_pcb'));F={f.GetReference():f for f in b.GetFootprints()};r=F['R1007'];assert all(len(b.GetConnectivity().GetConnectedTracks(p))==0 for p in r.Pads());r.SetPosition(vec((0,0)));reg=s.box(165,165,186.2,193);o=copper(b,reg,True);c=s.STRtree([g for rr,f in F.items() if rr!='R1007' for g in polys(f.GetCourtyard(k.B_CrtYd))]);n='/Audio/AUD_TX';tar=[xy(p) for t in b.GetTracks() if t.GetNetname()==n and (isinstance(t,k.PCB_VIA) or t.GetLayer()==2) for p in [t.GetStart(),t.GetEnd()]];tar=list(set(tar));print('TX anchors',tar);T=s.STRtree([g for g,nn in o[2] if nn!=n and not nn.startswith('FILL:')]);gg=s.STRtree([g for l,gr in o.items() if l!='drill' for g,nn in gr if nn!='GND' and not nn.startswith('FILL:')]);board=s.box(97.5,101,186.15,193.4);gland=s.union_all([g for z in b.Zones() if z.GetNetname()=='GND' and z.IsOnLayer(2) and not z.GetIsRuleArea() for g in polys(z.GetFilledPolysList(2))]);ok=[]
for angle in [0,90,180,-90]:
 r.SetOrientationDegrees(angle);cc=s.union_all(list(polys(r.GetCourtyard(k.B_CrtYd))));a=r.FindPadByNumber('1');d=r.FindPadByNumber('2');pa=xy(a.GetPosition());pb=xy(d.GetPosition());ga=s.union_all(list(polys(a.GetEffectivePolygon(2))));gb=s.union_all(list(polys(d.GetEffectivePolygon(2))));G=s.STRtree([g for g,nn in o[2] if nn!='GND' and not nn.startswith('FILL:')]);
 for tx,ty in tar:
  for dx,dy in sorted((itertools.product(np.arange(-3.0,3.1,.15),repeat=2)),key=lambda v:v[0]**2+v[1]**2):
   x,y=round(tx+dx-pa[0],4),round(ty+dy-pa[1],4);cg=sa.translate(cc,x,y)
   if not board.covers(cg) or len(c.query(cg,predicate='dwithin',distance=.1)):continue
   p=(x+pa[0],y+pa[1]);q=s.Point(x+pb[0],y+pb[1]);line=s.LineString([(tx,ty),p]);
   if len(T.query(sa.translate(ga,x,y),predicate='dwithin',distance=.205)) or len(G.query(sa.translate(gb,x,y),predicate='dwithin',distance=.205)) or len(T.query(line,predicate='dwithin',distance=.305)) or line.distance(sa.translate(gb,x,y))<.305:continue
   if not gland.covers(q) or len(gg.query(q,predicate='dwithin',distance=.455)):continue
   ok.append((line.length,x,y,angle,(tx,ty),p));break
if ok:
 _,x,y,ang,u,v=min(ok);r.SetOrientationDegrees(ang);r.SetPosition(vec((x,y)));tr=k.PCB_TRACK(b);tr.SetLayer(2);tr.SetStart(vec(u));tr.SetEnd(vec(v));tr.SetNet(b.FindNet(n));tr.SetWidth(200000);tr.SetUuid(k.KIID(uid('R1007-to-TX')))
 if tr.GetStart()!=tr.GetEnd():b.Add(tr)
else:
 xx=s.STRtree([g for l,gr in o.items() if l!='drill' for g,nn in gr if not nn.startswith('FILL:')]);dt=s.STRtree([g for g,nn in o['drill']]);r.SetOrientationDegrees(0);cc=s.union_all(list(polys(r.GetCourtyard(k.B_CrtYd))));pa=xy(r.FindPadByNumber('1').GetPosition());pb=xy(r.FindPadByNumber('2').GetPosition());
 for x,y in sorted(itertools.product(np.arange(165,185.7,.20),np.arange(172,192,.20)),key=lambda p:math.dist(p,(174.75,184.59))):
  cg=sa.translate(cc,x,y)
  if not board.covers(cg) or len(c.query(cg,predicate='dwithin',distance=.25)) or len(xx.query(cg,predicate='dwithin',distance=.08)):continue
  pp=[s.Point(x+t[0],y+t[1]) for t in [pa,pb]]
  if not gland.covers(pp[1]) or any(len(xx.query(p,predicate='dwithin',distance=.46)) or len(dt.query(p,predicate='dwithin',distance=.39)) for p in pp):continue
  r.SetPosition(vec((x,y)));print('R1007 dual via site',x,y);break
 else:raise RuntimeError('no qualified 2-via site')
 for pad in r.Pads():
  vi=k.PCB_VIA(b);vi.SetNet(pad.GetNet());vi.SetViaType(k.VIATYPE_THROUGH);vi.SetPosition(pad.GetPosition());vi.SetWidth(500000);vi.SetDrill(250000);vi.SetUuid(k.KIID(uid('R1007-'+pad.GetNumber())));b.Add(vi)
# Correct the candidate 1.8V working labels to validated 2.5V, no geometry change to this rail.
f=F['U1003'];f.SetValue(parts['U1003']['val']);f.SetField('MPN',parts['U1003']['mpn']);net=b.FindNet('/Audio/MIC_1V8');net.SetNetname('/Audio/MIC_2V5');k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(A/'tidyboard.kicad_pcb'),b)
