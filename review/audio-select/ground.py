"""Resolve remaining ground islands with registered 0.4/0.2 Type VII tools or short same-face GND returns. Never cross a no-route region."""
from geometry import *
import os,itertools,math,json
A=Path(project);W=Path(os.environ['TMPDIR']).parent;b=k.LoadBoard(str(A/'tidyboard.kicad_pcb'));F={f.GetReference():f for f in b.GetFootprints()};group=next((g for g in b.Groups() if g.GetName()=='Audio bounded repair 20000'),None)
if group is None:group=k.PCB_GROUP(b);group.SetName('Audio bounded repair 20000');b.Add(group)
reg=s.box(97.7,100.85,185.9,193.2);o=copper(b,reg,True);G=b.FindNet('GND');raw=[z for l,gr in o.items() if l!='drill' for z,n in gr if n!='GND' and not n.startswith('FILL:')];allT=s.STRtree(raw);df=s.STRtree([z for z,n in o['drill']]);B=s.STRtree([z for z,n in o[2] if n!='GND' and not n.startswith('FILL:')]);vs=[xy(t.GetPosition()) for t in b.GetTracks() if isinstance(t,k.PCB_VIA) and t.GetNetname()=='GND'];vt=s.STRtree([s.Point(v).buffer(.25) for v in vs]);P=s.union_all([g for z in b.Zones() if z.IsOnLayer(10) and z.GetNetname()=='GND' and not z.GetIsRuleArea() for g in polys(z.GetFilledPolysList(10))]);done=[]
for l,mp,area in json.load(open(W/'stitches.json'))['unresolved']:
 endpoints=[xy(F[r.split('.')[0]].FindPadByNumber(r.split('.')[1]).GetPosition()) for r in mp];best=None
 for p in endpoints:
  geom=s.Point(p);cx,cy=p
  if len(vt.query(geom,predicate='intersects')):continue
  for x,y in sorted(itertools.product(np.arange(cx-4,cx+4.01,.1),np.arange(cy-4,cy+4.01,.1)),key=lambda v:math.dist(v,p)):
   q=s.Point(x,y)
   if not reg.covers(q) or not P.covers(q) or len(allT.query(q,predicate='dwithin',distance=.358)) or len(df.query(q,predicate='dwithin',distance=.355)):continue
   path=s.LineString([p,(x,y)])
   if len(B.query(path,predicate='dwithin',distance=.228)):continue
   item=(math.dist(p,(x,y)),p,(x,y));best=min(best,item) if best else item;break
 if best:
  _,u,v=best;vi=k.PCB_VIA(b);vi.SetNet(G);vi.SetViaType(k.VIATYPE_THROUGH);vi.SetPosition(vec(v));vi.SetWidth(400000);vi.SetDrill(200000);vi.SetUuid(k.KIID(uid('extraG'+repr(mp))));b.Add(vi);group.AddItem(vi)
  if vec(u)!=vec(v):
   t=k.PCB_TRACK(b);t.SetLayer(2);t.SetNet(G);t.SetWidth(150000);t.SetStart(vec(u));t.SetEnd(vec(v));t.SetUuid(k.KIID(uid('extraGT'+repr(mp))));b.Add(t);group.AddItem(t)
  done.append((mp,best));print('relief',mp,best)
 else:print('no GND barrel',mp)
k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(A/'tidyboard.kicad_pcb'),b);json.dump(done,open(W/'extra-ground.json','w'),indent=1)
