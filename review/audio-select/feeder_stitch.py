"""Add ordinary matched radial-feeder through vias only where two actual +5V sheets overlap, away from existing lands and holes. Keep main ground planes mostly intact."""
from geometry import *
import sys,itertools,math
src,dst=sys.argv[1:3];b=k.LoadBoard(src);roi=s.box(110,113,181,147);o=copper(b,roi,True);others=s.STRtree([g for l,lst in o.items() if l!='drill' for g,n in lst if n!='+5V' and not n.startswith('FILL:')]);drills=s.STRtree([g for g,_ in o['drill']]);pads=s.STRtree([s.box(*bbox(p.GetBoundingBox())) for f in b.GetFootprints() for p in f.Pads() if roi.intersects(s.box(*bbox(p.GetBoundingBox())))]);net=b.FindNet('+5V');layers=[s.union_all([p for z in b.Zones() if z.IsOnLayer(l) and not z.GetIsRuleArea() and z.GetNetname()=='+5V' for p in polys(z.GetFilledPolysList(l))]) for l in (6,8,0,2)];over=(s.union_all([a.intersection(c) for a,c in itertools.combinations(layers,2)]) if len(sys.argv)>3 else layers[0].intersection(layers[1])).buffer(-.29);xyvias=[xy(t.GetPosition()) for t in b.GetTracks() if isinstance(t,k.PCB_VIA) and t.GetNetname()=='+5V'];placed=[]
for cx,cy,rad,num in ([(116.62,121.82,8,16),(124,126,7,12),(133,131,9,10),(140,133,8,12),(147.1,132.14,8,12),(174,121.77,7,6),(161,128,7,4)] if len(sys.argv)>3 else [(147.1,132.14,10,8),(116.62,121.82,10,8),(174,121.77,10,8),(131,132,10,5),(161,128,10,5)]):
 pts=list(itertools.product(np.arange(cx-rad,cx+rad,.45),np.arange(cy-rad,cy+rad,.45)));best=sorted(pts,key=lambda pp:math.dist((cx,cy),pp));cnt=0
 for pp in best:
  g=s.Point(pp)
  if not over.covers(g) or len(others.query(g,predicate='dwithin',distance=.455)) or len(drills.query(g,predicate='dwithin',distance=.4)) or len(pads.query(g,predicate='dwithin',distance=.40)) or min([math.dist(pp,v) for v in xyvias+placed],default=100)<(1.0 if len(sys.argv)>3 else 1.4):continue
  vi=k.PCB_VIA(b);vi.SetViaType(k.VIATYPE_THROUGH);vi.SetPosition(vec(pp));vi.SetNet(net);vi.SetWidth(500000);vi.SetDrill(250000);vi.SetUuid(k.KIID(uid('feeder stitch '+str((cx,cy,cnt)))));b.Add(vi);placed.append(pp);cnt+=1
  if cnt==num:break
print('new radial feeder barrels',len(placed),placed);k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(dst,b)
