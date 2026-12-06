"""Ordinary single-ended corridor trial; protect paired, Kelvin, critical control, switching and high-current copper. Searches real obstacles to add ordinary PTH fanouts, never a virtual vertical jump. 6L comparison is same seed/anchors/clearance/search budget with L3,L6 disallowed, not proof no other 6L route exists."""
import collections,math,sys,json,uuid,itertools,heapq
from pathlib import Path
from build import k,V,N,xy,Index,inside
from clearance import box
from shapely import Polygon,LineString,Point
SLOW=set('FAN_PWM TACHO GPIO2 GPIO3 GPIO14 GPIO15 GPIO18 GPIO19 GPIO20 GPIO21 GPIO22 GPIO23 GPIO24 GPIO25 GPIO27 NRPIBOOT LED_NPWR LED_NACT HDMI0_CEC HDMI0_HOTPLUG HDMI0_SCL HDMI0_SDA PWR_BUTTON PCIE_NCLKREQ PCIE_NRESET PCIE_NWAKE PCIE_PWR_EN OCC1 OCC2 SD_PWR_ON SS_MODE SS_ATT_N VBUS_EN'.split())
OLD=[k.F_Cu,k.B_Cu,k.In3_Cu,k.In4_Cu];NEW=[k.In2_Cu,k.In5_Cu];ALL=[k.F_Cu,k.In1_Cu,k.In2_Cu,k.In3_Cu,k.In4_Cu,k.In5_Cu,k.In6_Cu,k.B_Cu];D=.65;DR=.30;W=.20;GAP=.20

def main(src,dst,report,extra):
 b=k.LoadBoard(str(src));assert b.GetCopperLayerCount()==8;c=b.GetConnectivity();b.BuildConnectivity();ix=Index(ALL);holes=[];lands=[];zones=collections.defaultdict(list);pads=collections.defaultdict(list);gnd=[]
 for t in [*b.GetPads(),*b.GetTracks()]:
  ix.insert(t,None);p=xy(t.GetPosition());
  if isinstance(t,k.PAD):
   if t.GetDrillSize().x:holes.append((t.GetEffectiveHoleShape(),t.GetNetname()))
   else:lands.append(t.GetEffectiveShape(t.GetLayer()))
   if t.GetNetname() in SLOW:pads[t.GetNetname()].append(t)
  elif isinstance(t,k.PCB_VIA):
   r=t.GetDrillValue()//2;holes.append((k.SHAPE_CIRCLE(t.GetPosition(),r),t.GetNetname()));
   if t.GetNetname()=='GND':gnd.append(p)
 for z in b.Zones():
  if not z.GetIsRuleArea() and (z.GetNetname()=='GND' and z.GetLayer() in (k.F_Cu,k.B_Cu,k.In1_Cu,k.In6_Cu)):continue
  if z.GetIsRuleArea() and not z.GetDoNotAllowTracks() and not z.GetDoNotAllowVias():continue
  o=z.Outline();
  for j in range(o.OutlineCount()):
   co=o.Outline(j);pts=[xy(co.CPoint(i)) for i in range(co.PointCount())];g=Polygon(pts).buffer(0);
   if not g.is_empty:zones[z.GetLayer()].append((g,z.GetIsRuleArea(),z.GetDoNotAllowTracks(),z.GetDoNotAllowVias()))
 from maze import Maze
 mz=Maze(b,OLD+(NEW if extra else []),zones)
 def seg_ok(n,l,w,a,c,plane=True):
  if not inside(*a,w/2+.26) or not inside(*c,w/2+.26):return False
  s=k.SHAPE_SEGMENT(V(a),V(c),round(w*1e6));seen=set()
  for ij in ix.keys(s,l,GAP):
   for net,_,h in ix.tab[ij]:
    if net==n or id(h) in seen:continue
    seen.add(id(h));
    if s.Collide(h,round(GAP*1e6)-10):return False
  if plane and zones[l]:
   ln=LineString([a,c]) if a!=c else Point(a)
   if any((not ka or tr) and g.distance(ln)<w/2+GAP for g,ka,tr,vr in zones[l]):return False
  return True
 def via_ok(n,p):
  if not inside(*p,D/2+.26):return False
  hole=k.SHAPE_CIRCLE(V(p),round(DR/2*1e6));disc=k.SHAPE_CIRCLE(V(p),round(D/2*1e6));
  if any(k.SHAPE.Collide(hole,h,451000) for h,_ in holes) or any(k.SHAPE.Collide(disc,h,10000) for h in lands):return False
  if any(ka and vr and g.distance(Point(p))<D/2+.2 for ls in zones.values() for g,ka,tr,vr in ls):return False
  return all(seg_ok(n,l,D,p,p,False) for l in ALL)
 def paths(a,c):
  dx,dy=c[0]-a[0],c[1]-a[1];s=min(abs(dx),abs(dy));d,e=math.copysign(s,dx),math.copysign(s,dy)
  yield [a,c]
  for mid in [(a[0]+d,a[1]+e),(c[0]-d,c[1]-e),(a[0],c[1]),(c[0],a[1])]:yield [a,mid,c]
  for off in [0,1,-1,2,-2,4,-4,8,-8,12,-12,18,-18]:
   for side in [0,1]:
    m=(a[side]+c[side])/2+off;h=list(a);j=list(c);h[side]=j[side]=m;yield [a,tuple(h),tuple(j),c]
 def route(n,l,a,c):
  for pp in paths(a,c):
   pp=[tuple(round(v,6) for v in p) for i,p in enumerate(pp) if i==0 or p!=pp[i-1]]
   if all(seg_ok(n,l,W,u,v) for u,v in zip(pp,pp[1:])):return pp
 def entries(n,items):
  arr={};vs=[];esc=[]
  for t in items:
   if t.GetClass() in ('PCB_VIA','PAD'):
    p=xy(t.GetPosition());isvia=t.GetClass()=='PCB_VIA' or (t.GetClass()=='PAD' and t.GetDrillSize().x)
    if isvia:vs.append((p,None,None));continue
    arr[(p,t.GetLayer())]=0
   elif t.GetClass() in ('PCB_TRACK','PCB_ARC') and t.GetLayer() in OLD:
    for p in (xy(t.GetStart()),xy(t.GetEnd())):arr.setdefault((p,t.GetLayer()),1)
  for (p,l),prio in sorted(arr.items(),key=lambda v:(v[1],v[0])):
   if l not in (k.F_Cu,k.B_Cu):continue
   for d in [.85,1.15,1.55,2.1,2.8,3.5]:
    found=False
    for ang in [0,90,180,270,45,135,225,315]:
     q=tuple(round(p[i]+d*f(math.radians(ang)),6) for i,f in enumerate([math.cos,math.sin]));
     if seg_ok(n,l,W,p,q) and via_ok(n,q):esc.append((q,p,l));found=True;break
    if found:break
   if len(esc)>=5:break
  return vs+esc
 def ident(s):return k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'size25-functional:'+s)))
 def addseg(n,l,a,c):
  if a==c:return
  t=k.PCB_TRACK(b);t.SetUuid(ident(str((n,l,a,c))));t.SetStart(V(a));t.SetEnd(V(c));t.SetWidth(round(W*1e6));t.SetLayer(l);t.SetNetCode(b.FindNet(n).GetNetCode());b.Add(t);ix.insert(t,None);mz.insert(t)
 def addvia(n,p):
  t=k.PCB_VIA(b);t.SetUuid(ident(str((n,p))));t.SetPosition(V(p));t.SetViaType(k.VIATYPE_THROUGH);t.SetLayerPair(k.F_Cu,k.B_Cu);t.SetWidth(round(D*1e6));t.SetDrill(round(DR*1e6));t.SetNetCode(b.FindNet(n).GetNetCode());b.Add(t);ix.insert(t,None);mz.insert(t);holes.append((k.SHAPE_CIRCLE(V(p),150000),n));
 def ret(p):
  d,q=min((math.dist(p,v),v) for v in gnd)
  if d<=2:return (q,d,'existing')
  for r in [.95,1.25,1.6,1.9]:
   for ang in range(0,360,30):
    q=tuple(round(p[i]+r*f(math.radians(ang)),6) for i,f in enumerate([math.cos,math.sin]));
    if via_ok('GND',q):addvia('GND',q);gnd.append(q);return (q,r,'added')
  return (q,d,'existing only; remote')
 jobs=[];rec=[];skipped=[]
 for n,ps in sorted(pads.items()):
  seen=set();cc=[]
  for p in sorted(ps,key=N):
   if N(p) in seen:continue
   items=list(c.GetConnectedItems(p));seen.update(N(t) for t in items);cc.append(items)
  if len(cc)>1:jobs.append((n,cc))
 for n,cc in jobs:
  ent=[entries(n,it) for it in cc];edges=[];root=list(range(len(cc)))
  def rep(i):
   while root[i]!=i:i=root[i]
   return i
  for i,j in itertools.combinations(range(len(ent)),2):
   for a in ent[i]:
    for d in ent[j]:edges.append((math.dist(a[0],d[0])+2*int(a[1]!=None)+2*int(d[1]!=None),i,j,a,d))
  attempts=collections.Counter();
  for _,i,j,a,d in sorted(edges,key=lambda e:e[0]):
   if rep(i)==rep(j) or attempts[i,j]>=60:continue
   attempts[i,j]+=1
   if any(p and not (via_ok(n,q) and seg_ok(n,l,W,p,q)) for q,p,l in (a,d)):continue
   candidates=[]
   for l in OLD+(NEW if extra else []):
    pp=route(n,l,a[0],d[0]);
    if not pp and attempts[i,j]<=4:pp=mz.solve(l,a[0],d[0],lambda u,v:seg_ok(n,l,W,u,v));
    if pp:candidates.append((sum(math.dist(u,v) for u,v in zip(pp,pp[1:])),l,pp))
   if not candidates:continue
   old=[z for z in candidates if z[1] in OLD];new=[z for z in candidates if z[1] in NEW];choice=min(old) if old else min(new);dist,l,pp=choice
   for q,p,f in (a,d):
    if p:addseg(n,f,p,q);addvia(n,q)
   for u,v in zip(pp,pp[1:]):addseg(n,l,u,v)
   returns=[ret(a[0]),ret(d[0])] if l in NEW else [];rec.append(dict(net=n,layer=k.LayerName(l),width_mm=W,mm=dist,paths=pp,terminal_vias_new=[bool(a[1]),bool(d[1])],same_anchors_old_route_found=bool(old),return_vias=returns));root[rep(i)]=rep(j)
  rem=len({rep(i) for i in range(len(cc))});
  if rem>1:skipped.append((n,rem,len(cc),list(map(len,ent))))
  print(n,len(cc),'->',rem,flush=True)
 b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(dst),b);report.write_text(json.dumps(dict(routes=rec,unclosed=skipped,allowed_new_layers=extra,source=str(src.name),board_sha256=__import__('hashlib').sha256(dst.read_bytes()).hexdigest()),indent=1)+'\n')
if __name__=='__main__':main(*map(Path,sys.argv[1:4]),bool(int(sys.argv[4])))
