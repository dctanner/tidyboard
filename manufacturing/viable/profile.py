"""Create a rounded rectangle or a SINGLE open-contour outline around the routed
assemblage. Never subtract internal holes. Plated, thermal, silk, mate and private
pour masks are measured on the incoming rectangle. Analytic Edge.Cuts radius at
every corner; accept only after comparing the saved kicad contour to those masks.
"""
from local import *
from obligation import masks,region
from shapely import box,Polygon,Point,union_all
from shapely.geometry.polygon import orient
import numpy as np

def profile(src,dst,report,mode,closing,pad,tol,rad):
 b=k.LoadBoard(str(src));jack=b.FindFootprintByReference('J201');east=jack.GetX()/1e6+16.35 if jack.GetOrientationDegrees()==90 and jack.IsFlipped() else None;base,need=masks(b,east);x,y,X,Y=need.bounds;X=math.ceil((X+pad)*10)/10. if east is None else east;Y=min(base.bounds[3],math.ceil((Y+pad)*10)/10.);limits=box(x,y,X,Y);assert need.difference(limits).area<1e-6,'non-mouth obligation beyond cable tangent';raw=[(x,y),(X,y),(X,Y),(x,Y)];
 if mode=='rectangle':
  # independently tangent radii, not polygon notches masquerading as rectangle
  rr=[]
  for i,v in enumerate(raw):
   lo,hi=1.,min(X-x,Y-y)*.49
   for _ in range(13):
    r=(lo+hi)/2;cx=x+r if i in (0,3) else X-r;cy=y+r if i in (0,1) else Y-r
    wedge=box(min(v[0],cx),min(v[1],cy),max(v[0],cx),max(v[1],cy)).difference(Point(cx,cy).buffer(r,quad_segs=48));
    if wedge.intersects(need):hi=r
    else:lo=r
   rr.append(max(1.,math.floor(lo*10)/10-.2))
  nodes=[(*v,r) for v,r in zip(raw,rr)]
 else:
  # All protected islands are physically joined; fill every enclosed void before
  # simplifying. Use a positive offset, then clamp to existing connector lips.
  extra=[]
  from shapely import get_parts
  for axis,lvl,side in [(0,x,1),(1,y,1),(0,X,-1),(1,Y,-1)]:
   band=box(lvl-.50,y-1,lvl+.50,Y+1) if axis==0 else box(x-1,lvl-.50,X+1,lvl+.50)
   for z in get_parts(need.intersection(band)):
    if z.is_empty:continue
    a,h,c,H=z.bounds;d=lvl+side*1.5;extra.append(box(min(lvl,d),h-1.5,max(lvl,d),H+1.5) if axis==0 else box(a-1.5,min(lvl,d),c+1.5,max(lvl,d)))
  guide=union_all([need,*extra]).intersection(limits)
  fused=guide.buffer(closing,quad_segs=16).buffer(-closing,quad_segs=16);assert fused.geom_type=='Polygon'
  g=Polygon(fused.exterior).buffer(pad,quad_segs=12).simplify(tol).intersection(limits);assert g.geom_type=='Polygon' and g.buffer(-3).geom_type=='Polygon';g=orient(g,1);raw=[(round(x,5),round(y,5)) for x,y in g.exterior.coords[:-1]]
  changed=True
  while changed:
   changed=False
   for i,v in enumerate(raw):
    a,c=raw[i-1],raw[(i+1)%len(raw)];u=math.dist(a,v);w=math.dist(c,v);direct=math.dist(a,c)
    if min(w,u)<.12 or u+w-direct<.0015:
     del raw[i];changed=True;break
  # Clipping a buffered curve at a cable datum can leave a tiny bevel. Remove
  # that bevel only by testing both endpoints and its adjacent tangent-line
  # intersection against the complete protected projection. No micro-radii.
  def rlimit(i):
   a,v,c=raw[i-1],raw[i],raw[(i+1)%len(raw)];u,w=math.dist(a,v),math.dist(c,v);ang=math.acos(min(1,max(-1,((a[0]-v[0])*(c[0]-v[0])+(a[1]-v[1])*(c[1]-v[1]))/(u*w))));return .43*min(u,w)*math.tan(ang/2)
  while min(map(rlimit,range(len(raw))))<1.1:
   j=min(range(len(raw)),key=rlimit);i=(j-1)%len(raw) if math.dist(raw[j-1],raw[j])<=math.dist(raw[j],raw[(j+1)%len(raw)]) else j;rot=raw[i:]+raw[:i];a,p,q,c=rot[-1],rot[0],rot[1],rot[2];dx=p[0]-a[0];dy=p[1]-a[1];ex=c[0]-q[0];ey=c[1]-q[1];det=dx*ey-dy*ex;opts=[rot[1:],[rot[0],*rot[2:]]]
   if abs(det)>1e-6:
    t=((q[0]-a[0])*ey-(q[1]-a[1])*ex)/det;z=a[0]+t*dx,a[1]+t*dy
    if math.dist(z,p)<4:opts.append([z,*rot[2:]])
   choices=[]
   for v in opts:
    u=Polygon(v)
    if u.is_valid and limits.buffer(.0001).covers(u):choices.append((round(need.difference(u).area,6),u.area,v))
   assert choices,'unrecoverable bevel';raw=min(choices,key=lambda t:t[:2])[2]
  while True:
   gone=next((j for j,v in enumerate(raw) if math.dist(raw[j-1],v)+math.dist(raw[(j+1)%len(raw)],v)-math.dist(raw[j-1],raw[(j+1)%len(raw)])<1.e-7),None)
   if gone is None:break
   del raw[gone]
  nodes=[]
  for j,v in enumerate(raw):
   a,c=raw[j-1],raw[(j+1)%len(raw)];u,w=math.dist(a,v),math.dist(c,v);angle=math.acos(min(1,max(-1,((a[0]-v[0])*(c[0]-v[0])+(a[1]-v[1])*(c[1]-v[1]))/(u*w))));maxr=.43*min(u,w)*math.tan(angle/2);nodes.append((*v,min(rad,maxr)))
 corner(b,nodes);p=k.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(p,False) and p.OutlineCount()==1;g=region(p);lost=need.difference(g);print('area',g.area,'lost',lost.area,'minR',min(v[-1] for v in nodes),'n',len(nodes),flush=True);stats=dict(source=hashlib.sha256(src.read_bytes()).hexdigest(),mode=mode,nodes=nodes,bounds=g.bounds,area=g.area,perimeter=g.length,required=need.area,lost=lost.area,lost_bounds=lost.bounds if not lost.is_empty else [],min_radius=min(v[-1] for v in nodes),density=g.area/((g.bounds[2]-g.bounds[0])*(g.bounds[3]-g.bounds[1])));report.write_text(json.dumps(stats,indent=1)+'\n');assert lost.area<.00012 and min(v[-1] for v in nodes)>=1.,stats['lost_bounds'];assert g.buffer(-3).geom_type=='Polygon';b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(dst),b)
if __name__=='__main__':profile(*map(Path,sys.argv[1:4]),sys.argv[4],*map(float,sys.argv[5:]))
