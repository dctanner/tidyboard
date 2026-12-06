"""Conservative common 0.50-mm obstacle raster on the active routing foils. Every proposed simplified stroke is rechecked against the native clearance geometries; raster clearance alone cannot accept a path."""
import math,collections,itertools
import numpy as np
from PIL import Image,ImageDraw
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from cells import k,xy
from build import X,Y,W,H
class Maze:
 h=.5
 def __init__(self,b,layers,zones):
  self.cache={};self.img={l:Image.new('L',(int(W/self.h)+1,int(H/self.h)+1),0) for l in layers}
  for t in [*b.GetPads(),*b.GetTracks()]:self.insert(t)
  for l in layers:
   for g,ka,tr,vr in zones[l]:
    if not ka or tr:
     for geo in getattr(g,'geoms',[g]):self.polygon(l,geo.buffer(.51).exterior.coords)
 def polygon(self,l,points):ImageDraw.Draw(self.img[l]).polygon([((x-X)/self.h,(y-Y)/self.h) for x,y in points],fill=1)
 def insert(self,t):
  for l in self.img:
   if not t.IsOnLayer(l):continue
   self.cache.pop(l,None);p=k.SHAPE_POLY_SET();t.TransformShapeToPolygon(p,l,465000,12000,k.ERROR_OUTSIDE)
   for j in range(p.OutlineCount()):
    c=p.Outline(j);self.polygon(l,[xy(c.CPoint(i)) for i in range(c.PointCount())])
 def graph(self,l):
  if l not in self.cache:
   a=np.array(self.img[l]);a[:2,:]=a[-2:,:]=a[:,:2]=a[:,-2:]=1;ny,nx=a.shape;ids=np.arange(nx*ny).reshape(a.shape);I=[];J=[];V=[]
   for dx,dy in [(1,0),(0,1),(1,1),(-1,1)]:
    xx=np.arange(max(0,-dx),min(nx,nx-dx));yy=np.arange(max(0,-dy),min(ny,ny-dy));xx,yy=np.meshgrid(xx,yy);ok=(a[yy,xx]|a[yy+dy,xx+dx]|a[yy,xx+dx]|a[yy+dy,xx])==0;i,j=ids[yy[ok],xx[ok]],ids[yy[ok]+dy,xx[ok]+dx];I+= [i,j];J+=[j,i];V += [np.full(len(i),math.hypot(dx,dy))]*2
   self.cache[l]=(a,coo_matrix((np.concatenate(V),(np.concatenate(I),np.concatenate(J))),shape=(nx*ny,nx*ny)).tocsr())
  return self.cache[l]
 def solve(self,l,a,c,seg_ok):
  pix,gr=self.graph(l);ny,nx=pix.shape
  def pt(i): y,x=divmod(i,nx);return (X+x*self.h,Y+y*self.h)
  def near(p):
   x0,y0=round((p[0]-X)/self.h),round((p[1]-Y)/self.h);opts=[]
   for y in range(max(0,y0-7),min(ny,y0+8)):
    for x in range(max(0,x0-7),min(nx,x0+8)):
     if not pix[y,x]:i=int(y*nx+x);opts.append((math.dist(pt(i),p),i))
   return list(itertools.islice((i for _,i in sorted(opts) if seg_ok(p,pt(i))),4))
  A,B=near(a),near(c)
  if not A or not B:return
  dist,pred=dijkstra(gr,indices=A,return_predecessors=True);d,i,j=min((dist[i,j],i,j) for i in range(len(A)) for j in B)
  if not math.isfinite(d):return
  path=[c,pt(j)]
  while j!=A[i]:j=pred[i,j];path.append(pt(j))
  path.append(a);path.reverse();out=[a];i=0
  while i<len(path)-1:
   ok=next((j for j in range(len(path)-1,i,-1) if seg_ok(out[-1],path[j])),None)
   if ok is None:return
   i=ok
   if path[i]!=out[-1]:out.append(path[i]);
  return out
