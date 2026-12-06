"""Re-home the suppression cell on the real retired fuse bay. Place two existing
SMD parts on the underside and route only ADAPTER/COIL/GND on surviving native
copper. A finite search; native/fresh foil/assembly verification remains required.
"""
import argparse,collections,heapq,json,math,sys,uuid
from pathlib import Path
import numpy as np, pcbnew as k, shapely as s
from shapely.affinity import translate
from scipy.ndimage import distance_transform_edt
P=argparse.ArgumentParser();P.add_argument('board',type=Path);P.add_argument('--variant',type=int,default=0);a=P.parse_args();B=a.board.resolve();b=k.LoadBoard(str(B));num=1e6;V=lambda p:k.VECTOR2I(*[round(n*num) for n in p]);xy=lambda p:tuple(n/num for n in p);uid=lambda t:t.m_Uuid.AsString();F={f.GetReference():f for f in b.GetFootprints()};Ls=[k.B_Cu,k.In2_Cu,k.In3_Cu,k.F_Cu];bay=s.box(166.135,162.705,173.365,179.195);u=0;oldap=xy(F['R301'].FindPadByNumber('1').GetPosition());coil='/battery/COIL';ad='/battery/ADAPTER';
trash=[t for t in b.GetTracks() if t.GetNetname()==coil]
for t in trash:
 group=t.GetParentGroup()
 if group:group.RemoveItem(t)
 b.Remove(t)
def poly(o):
 gs=[]
 for i in range(o.OutlineCount()):
  c=o.COutline(i);pts=[xy(c.CPoint(j)) for j in range(c.PointCount())]
  if len(pts)>2:gs.append(s.Polygon(pts).buffer(0))
 return s.union_all(gs)
metals=[collections.defaultdict(list) for l in Ls];holes=[];court=[];bbox=s.box(143,133,182,190)
for r,f in F.items():
 if r in ['R301','D301']:continue
 g=poly(f.GetCourtyard(k.B_CrtYd));
 if not g.is_empty and g.intersects(bbox):court.append(g)
 for p in f.Pads():
  for ix,l in enumerate(Ls):
   if p.IsOnLayer(l):
    g=poly(p.GetEffectivePolygon(l));
    if g.intersects(bbox):metals[ix][p.GetNetname()].append(g)
  if p.GetDrillSize().x:holes.append(s.Point(xy(p.GetPosition())).buffer(max(p.GetDrillSize())/2e6))
for t in b.GetTracks():
 if isinstance(t,k.PCB_VIA):
  g=s.Point(xy(t.GetPosition())).buffer(t.GetWidth(k.F_Cu)/2e6);holes.append(s.Point(xy(t.GetPosition())).buffer(t.GetDrillValue()/2e6))
  if g.intersects(bbox):
   for m in metals:m[t.GetNetname()].append(g)
 elif t.GetLayer() in Ls:
  if isinstance(t,k.PCB_ARC):
   o=k.SHAPE_POLY_SET();t.TransformShapeToPolygon(o,t.GetLayer(),0,3000,k.ERROR_OUTSIDE);g=poly(o)
  else:g=s.LineString([xy(t.GetStart()),xy(t.GetEnd())]).buffer(t.GetWidth()/2e6)
  if g.intersects(bbox):metals[Ls.index(t.GetLayer())][t.GetNetname()].append(g)
# Keep the two parts over the retired bay, with a hard preference for terminals
# clear of previously explicit copper. Ground pours may refill around them.
tree=s.STRtree(court);pads=s.STRtree([g for gs in metals[0].values() for g in gs]);hs=s.STRtree(holes);cands={}
for r in ['R301','D301']:
 f=F[r];f.Flip(f.GetPosition(),k.FLIP_DIRECTION_TOP_BOTTOM);lst=[]
 for deg in [0,90,180,270]:
  f.SetOrientationDegrees(deg);orig=xy(f.GetPosition());cc=translate(poly(f.GetCourtyard(k.B_CrtYd)),-orig[0],-orig[1]);pg=s.union_all([translate(poly(p.GetEffectivePolygon(k.B_Cu)),-orig[0],-orig[1]) for p in f.Pads()]);
  for x in np.arange(164.0,176.0,.50):
   for y in np.arange(160.5,180.1,.50):
    g=translate(cc,x,y);land=translate(pg,x,y);over=bay.intersection(g).area
    if over<8 or len(tree.query(g,predicate='dwithin',distance=.17)) or len(pads.query(land,predicate='dwithin',distance=.31)) or len(hs.query(g,predicate='dwithin',distance=.28)):continue
    lst.append((float(over),float(x),float(y),deg,g))
 cands[r]=sorted(lst,key=lambda z:(-z[0],z[1],z[2],z[3]))
print('legal pad/court/hole placements',[(r,len(z))for r,z in cands.items()],flush=True);pairs=[]
for r in cands['R301'][:450]:
 for d in cands['D301'][:450]:
  if r[4].distance(d[4])>=.25:
   pairs.append((-(r[0]+d[0])+.11*abs(r[2]-d[2]),r,d))
pairs.sort(key=lambda z:(z[0],z[1][:4],z[2][:4]));assert pairs,'no dual bay site';score,R,D=pairs[a.variant];print('placement',R[:4],D[:4],flush=True)
for r,site in [('R301',R),('D301',D)]:
 f=F[r];_,x,y,ang,_=site;f.SetOrientationDegrees(ang);f.SetPosition(V((x,y)))
 for p in f.Pads():metals[0][p.GetNetname()].append(poly(p.GetEffectivePolygon(k.B_Cu)))
# Grid A*: each candidate segment/via is later checked in native and CAM. Four
# existing routing layers; the two uninterrupted reference planes cannot be used
# for signal legs. Clearance uses all original explicit metal, bodies and holes.
pitch=.18;xs=np.arange(143.,182.+pitch,pitch);ys=np.arange(133.,190.+pitch,pitch);X,Y=np.meshgrid(xs,ys);ny,nx=X.shape;pts=s.points(X.ravel(),Y.ravel());step=[(i,j,math.hypot(i,j))for i,j in [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]];grid=lambda p:(int(round((p[1]-ys[0])/pitch)),int(round((p[0]-xs[0])/pitch)));pos=lambda i,j:(xs[j],ys[i]);additions=[]
def routed(net,src,dst,width=.20):
 global u
 masks=[];obss=[];flat=s.Polygon();
 for ix,m in enumerate(metals):
  obs=s.union_all([g for n,gs in m.items() if n!=net for g in gs]);obss.append(obs);deny=obs.buffer(.235+width/2);s.prepare(deny);masks.append(~s.intersects(deny,pts).reshape(ny,nx));
 vobs=s.union_all([*obss,*holes]).buffer(.6);s.prepare(vobs);vm=~s.intersects(vobs,pts).reshape(ny,nx);masks=np.array(masks);owners={};parent={};q=[];dists={};goals=[]
 def anchors(l,p,kind):
  i,j=grid(p);res=[]
  for y in range(i-4,i+5):
   for x in range(j-4,j+5):
    if 0<=x<nx and 0<=y<ny and masks[l,y,x] and s.LineString([p,pos(y,x)]).distance(obss[l])>.225+width/2:res.append(((l,y,x),math.dist(p,pos(y,x))));
  return sorted(res,key=lambda z:z[1])[:8]
 ends={z:(p,dd)for l,p in dst for z,dd in anchors(l,p,'end')};assert ends,('blocked destination',net,dst);target=np.array(list(ends));by,bx=target[:,1].mean(),target[:,2].mean();
 H=lambda y,x:pitch*math.hypot(y-by,x-bx)
 for l,p in src:
  for z,dd in anchors(l,p,'start'):
   if z not in dists or dd<dists[z]:dists[z]=dd;owners[z]=p;heapq.heappush(q,(dd+H(z[1],z[2]),dd,z))
 assert q,('blocked origin',net,src)
 while q:
  _,dist,z=heapq.heappop(q);l,i,j=z
  if dist>dists[z]:continue
  if z in ends:break
  options=[((l,i+di,j+dj),pitch*w) for di,dj,w in step if 0<=i+di<ny and 0<=j+dj<nx and masks[l,i+di,j+dj] and (di==0 or dj==0 or (masks[l,i+di,j] and masks[l,i,j+dj]))];
  if vm[i,j]:options.extend([((nl,i,j),4.0)for nl in range(4) if l!=nl and masks[nl,i,j]])
  for v,vd in options:
   cd=dist+vd
   if cd<dists.get(v,1e9)-1e-9:dists[v]=cd;parent[v]=z;heapq.heappush(q,(cd+H(v[1],v[2]),cd,v))
 else:raise ValueError(('no route',net,src,dst))
 path=[z];
 while path[-1] in parent:path.append(parent[path[-1]])
 path.reverse();ww=[(path[0][0],owners[path[0]]),*[(l,pos(y,x))for l,y,x in path],(z[0],ends[z][0])];simple=[ww[0]]
 for c,next_ in zip(ww[1:-1],ww[2:]):
  l,p=c;l0,p0=simple[-1];l1,p1=next_
  if l!=l0 or l!=l1 or abs((p[0]-p0[0])*(p1[1]-p[1])-(p[1]-p0[1])*(p1[0]-p[0]))>1e-8:simple.append(c)
 simple.append(ww[-1]);n=b.FindNet(net);
 for (la,p),(lb,q) in zip(simple,simple[1:]):
  if la!=lb:
   assert math.dist(p,q)<1e-5;t=k.PCB_VIA(b);t.SetPosition(V(p));t.SetViaType(k.VIATYPE_THROUGH);t.SetWidth(660000);t.SetDrill(300000);g=s.Point(p).buffer(.33);holes.append(s.Point(p).buffer(.15));
   for m in metals:m[net].append(g)
  else:
   if math.dist(p,q)<.000001:continue
   t=k.PCB_TRACK(b);t.SetLayer(Ls[la]);t.SetWidth(round(width*1e6));t.SetStart(V(p));t.SetEnd(V(q));metals[la][net].append(s.LineString([p,q]).buffer(width/2))
  t.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,f'compact-underside-cell/{net}/{u}'))));u+=1;t.SetNet(n);b.Add(t);t.SetNet(n)
 additions.append((net,[(Ls[l],list(map(float,p)))for l,p in simple]));print('routed',net,len(simple),'nodes',flush=True)
P0=lambda r,p:xy(F[r].FindPadByNumber(p).GetPosition());K=P0('K301','A1');routed(ad,[(3,oldap)],[(0,P0('R301','1'))]);routed(coil,[(0,P0('R301','2'))],[(0,P0('D301','1'))]);routed(coil,[(0,P0('D301','1'))],[(l,K)for l in range(4)]);# GND D301.2 is connected by bottom plane if native CAM agrees.
k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(B),b);(B.parent/'bay-route.json').write_text(json.dumps(dict(stations=additions,placements={'R301':R[:4],'D301':D[:4]},method='bounded A* for passive relay feed and coil. No current-carrying branch downgraded.'),indent=2)+'\n')
