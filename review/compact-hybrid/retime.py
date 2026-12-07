"""Relax USB30_D copper joints against registered mate and actual obstacles. No new vias, width or group edits. Search only upstream of J530 fork, no disturbance of the USB31/PCIe/HDMI trunks."""
import sys,math,collections,json
from pathlib import Path
import numpy as np,shapely as s,pcbnew as k
from shapely.ops import nearest_points
B=Path(sys.argv[1]);b=k.LoadBoard(str(B));xy=lambda p:tuple(v/1e6 for v in p);V=lambda p:k.VECTOR2I(*(round(q*1e6) for q in p));uid=lambda t:t.m_Uuid.AsString();rows=[];goal=float(sys.argv[2]) if len(sys.argv)>2 else 3.58
for l in (k.F_Cu,k.B_Cu):
 tr=list(b.GetTracks());allseg={};obs=[]
 for t in [*tr,*b.GetPads()]:
  if not t.IsOnLayer(l):continue
  n=t.GetNetname();o=k.SHAPE_POLY_SET();t.TransformShapeToPolygon(o,l,0,2000,k.ERROR_OUTSIDE);gg=[]
  for i in range(o.OutlineCount()):
   c=o.COutline(i);g=s.Polygon([xy(c.CPoint(j)) for j in range(c.PointCount())]).buffer(0);gg.append(g)
  if not gg:continue
  obs.append((n,uid(t),s.union_all(gg)))
 for pol in ('N','P'):
  n='USB30_D_'+pol;sign=1 if pol=='P' else -1;mate='USB30_D_'+('N' if pol=='P' else 'P');paths=[t for t in tr if t.GetNetname()==n and t.IsOnLayer(l)];degree=collections.defaultdict(list)
  for t in paths:
   degree[xy(t.GetStart())].append(t);degree[xy(t.GetEnd())].append(t)
  centers=s.union_all([s.LineString([xy(t.GetStart()),xy(t.GetEnd())]) for t in tr if t.GetNetname()==mate and t.GetLayer()==l and t.GetClass()=='PCB_TRACK']);others=s.STRtree([g for net,i,g in obs if net not in (n,mate)]);mategeo=s.STRtree([g for net,i,g in obs if net==mate]);own=[(i,g) for net,i,g in obs if net==n];owngeo=s.STRtree([g for i,g in own]); choices=[]
  def metric(lines):
   return sum(p.length*float(np.mean(np.minimum(abs(s.distance(s.line_interpolate_point(p,[.125,.375,.625,.875],normalized=True),centers)-.315),2.))) for p in lines)
  for z,ts in degree.items():
   if not 140<z[0]<179 or not 105<z[1]<168 or len(ts)!=2 or not all(t.GetClass()=='PCB_TRACK' and t.GetWidth()==160000 for t in ts):continue
   A,C=ts;p=np.array(z);a=np.array(xy(A.GetEnd()) if xy(A.GetStart())==z else xy(A.GetStart()));c=np.array(xy(C.GetEnd()) if xy(C.GetStart())==z else xy(C.GetStart()));orig=math.dist(p,a)+math.dist(p,c);ids={uid(t) for t in ts};ll=lambda zp:[s.LineString([a,zp]),s.LineString([zp,c])];m0=metric(ll(p));ch=s.LineString([a,c]);t0=np.array(ch.interpolate(ch.project(s.Point(p))).coords[0]);m=np.array(nearest_points(s.Point(p),centers)[1].coords[0]);d=p-m;tar=m+d*.315/max(np.linalg.norm(d),1e-10);norm=np.array([c[1]-a[1],a[0]-c[0]])/max(1e-12,np.linalg.norm(c-a));best=None
   for dest in [t0,tar,p+norm*.8,p-norm*.8,p+norm*1.6,p-norm*1.6]:
    for ratio in [.25,.5,.75,1.0]:
     new=p+(dest-p)*ratio;delta=math.dist(a,new)+math.dist(new,c)-orig
     if sign*delta<.001 or np.dot(new-a,c-new)<0 or min(math.dist(a,new),math.dist(c,new))<.10:continue
     l1,l2=ll(new);line=s.LineString([a,new,c]); dm=metric([l1,l2])-m0
     if dm>-.0001 or others.query(line,predicate='dwithin',distance=.286).size or mategeo.query(line,predicate='dwithin',distance=.231).size:continue
     # No shortcut across a hairpin or a neighbouring coincident endcap.
     vicinity=owngeo.query(line,predicate='dwithin',distance=.081)
     if any(own[i][0] not in ids and own[i][1].distance(s.Point(a))>.081 and own[i][1].distance(s.Point(c))>.081 for i in vicinity):continue
     score=(sign*delta-.5*dm);opt=(score,delta,dm,tuple(new));best=max(best,opt) if best else opt
   if best:choices.append((best,z,ts))
  used=set();added=[]
  for (score,delta,dm,new),z,ts in sorted(choices,key=lambda e:-e[0][0]):
   ids={uid(t) for t in ts};line=s.LineString([xy(ts[0].GetEnd()) if xy(ts[0].GetStart())==z else xy(ts[0].GetStart()),new,xy(ts[1].GetEnd()) if xy(ts[1].GetStart())==z else xy(ts[1].GetStart())]);
   if ids&used or abs(goal-sign*delta)>=abs(goal) or any(line.distance(g)<.45 for g in added):continue
   for t in ts:
    if xy(t.GetStart())==z:t.SetStart(V(new))
    else:t.SetEnd(V(new))
   rows.append(dict(net=n,layer=l,old=z,new=new,length_delta=delta,mate_pitch_integral_delta=dm));used|=ids;added.append(line);goal-=sign*delta
print('joints',len(rows),'remaining',goal,flush=True);k.SaveBoard(str(B),b);Path(sys.argv[3]).write_text(json.dumps(rows,indent=1)+'\n')
