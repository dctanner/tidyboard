"""Independent constant-width, two-ended routing between real plated/surface pads. Raster only generates candidates; validate entire physical buffered path against foreign copper. No new barrels for the trunks."""
import math,heapq,os,json,uuid
from pathlib import Path
import pcbnew as k,numpy as np,shapely as s
from shapely import LineString,Point,STRtree,Polygon,union_all
O=Path(os.environ['TMPDIR']);B=O/'project/tidyboard.kicad_pcb';b=k.LoadBoard(str(B));mm=lambda p:(p.x/1e6,p.y/1e6);V=lambda p:k.VECTOR2I(*[round(t*1e6) for t in p]);D={};EX={};g=.40;bb=b.GetBoardEdgesBoundingBox();x0,y0=bb.GetLeft()/1e6+1,bb.GetTop()/1e6+1;nx=int((bb.GetWidth()/1e6-2)/g);ny=int((bb.GetHeight()/1e6-2)/g);xx,yy=np.meshgrid(np.arange(nx)*g+x0,np.arange(ny)*g+y0);levels=[k.In2_Cu,k.In3_Cu,k.F_Cu,k.B_Cu];
for l in levels:
 curves=[]
 for o in [*b.GetPads(),*b.GetTracks()]:
  if not o.IsOnLayer(l):continue
  if isinstance(o,k.PAD) and o.GetDrillSize().x>0 and not o.IsOnCopperLayer() and o.GetAttribute()==k.PAD_ATTRIB_NPTH:pass
  ps=k.SHAPE_POLY_SET();o.TransformShapeToPolygon(ps,l,0,2000,k.ERROR_OUTSIDE);parts=[]
  for i in range(ps.OutlineCount()):
   c=ps.Outline(i);parts.append(Polygon([mm(c.CPoint(j)) for j in range(c.PointCount())]).buffer(0))
  if parts:curves.append((union_all(parts),o.GetNetname()))
 D[l]=curves;EX[l]=[]
F={f.GetReference():f for f in b.GetFootprints()};p=lambda r,n:F[r].FindPadByNumber(str(n));dist=math.dist;result=[]

def attempt(a,z,n,l,w,other):
 # Geometric obstacle envelope, including radial gap and a 0.03 mm discretization guard. Conservative: all existing copper, no hidden logical jumps.
 obs=union_all([v for v,q in D[l]+EX[l] if n!=q]).buffer(w/2+.25);s.prepare(obs);free=~s.intersects_xy(obs,xx,yy);free&=(xx>=x0+w/2)&(yy>=y0+w/2)&(xx<=x0+nx*g-w/2)&(yy<=y0+ny*g-w/2)
 def point(idx):j,i=divmod(idx,nx);return (x0+i*g,y0+j*g)
 def valid(a,z):return not obs.intersects(LineString([a,z]))
 if not valid(a,a) or not valid(z,z):return
 def near(a):
  i=round((a[0]-x0)/g);j=round((a[1]-y0)/g);p=sorted((dist(a,point(J*nx+I)),J*nx+I) for I in range(max(0,i-3),min(nx,i+4)) for J in range(max(0,j-3),min(ny,j+4)) if free[J,I]);return next((u for _,u in p if valid(a,point(u))),None)
 u=near(a);v=near(z)
 if u is None or v is None:return
 if valid(a,z):return [a,z]
 cost={u:0};prev={};Q=[(dist(point(u),point(v)),0,u)];vis=set()
 while Q:
  _,d,t=heapq.heappop(Q)
  if t in vis:continue
  vis.add(t)
  if t==v:break
  j,i=divmod(t,nx)
  for dj,di in [(0,1),(1,0),(0,-1),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)]:
   I,J=i+di,j+dj
   if not (0<=I<nx and 0<=J<ny and free[J,I]):continue
   f=J*nx+I;dc=d+g*(1.414214 if di*dj else 1.0)
   if dc>=cost.get(f,1e15):continue
   if not valid(point(t),point(f)):continue
   cost[f]=dc;prev[f]=t;heapq.heappush(Q,(dc+dist(point(f),point(v)),dc,f))
 if v not in vis:return
 t=v;raw=[z,point(v)]
 while t!=u:t=prev[t];raw.append(point(t))
 raw.append(a);raw.reverse();res=[a];i=0
 while i<len(raw)-1:
  j=len(raw)-1
  while j>i+1 and not valid(raw[i],raw[j]):j-=1
  if not valid(raw[i],raw[j]):return
  if dist(res[-1],raw[j])>1e-6:res.append(raw[j]);
  i=j
 return res
work=[('F201',1,'J201',2,2.4),('F201',2,'K301',11,2.5),('K301',12,'Q301',3,2.2),('Q201',2,'Q202',2,1.8),('J401',1,'Q101',2,1.5),('Q101',3,'Q102',3,1.5),('J800',2,'C911',1,1.3),('J301',1,'Q301',2,2.2),('R201',2,'Q201',3,1.55),('J203',4,'J201',1,.50)]
for r,num,sr,num2,w in work:
 a=p(r,num);z=p(sr,num2);n=a.GetNetname();assert n==z.GetNetname();start,end=mm(a.GetPosition()),mm(z.GetPosition());Ls=[l for l in levels if a.IsOnLayer(l) and z.IsOnLayer(l)];paths=[]
 for l in Ls:
  path=attempt(start,end,n,l,w,None)
  if path:
   length=LineString(path).length;paths.append((length+(0 if l in levels[:2] else 1.5),l,path,length))
   if length<dist(start,end)*1.06:break
 if not paths:result.append({'net':n,'pads':[r+str(num),sr+str(num2)],'blocked_width_mm':w});continue
 _,l,path,length=min(paths);EX[l].append((LineString(path).buffer(w/2),n));key=r+str(num)+'-'+sr+str(num2)+'-trunk';
 for i,(a,z) in enumerate(zip(path,path[1:])):
  t=k.PCB_TRACK(b);t.SetStart(V(a));t.SetEnd(V(z));t.SetWidth(k.FromMM(w));t.SetLayer(l);t.SetNetCode(b.FindNet(n).GetNetCode());t.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'eight-core/'+key+str(i)))));b.Add(t)
 result.append({'net':n,'pads':[r+str(num),sr+str(num2)],'width_mm':w,'layer':k.LayerName(l),'length_mm':length,'path':path});print(n,w,length,flush=True)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(B),b);(O/'trunks.json').write_text(json.dumps(result,indent=1)+'\n')
