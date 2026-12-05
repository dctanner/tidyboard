"""Consolidate a valid outline into a few real tangents without shaving any of
its validated occupied projection. Greedy finite-line removal / tangent merge.
The native gate tests the true mask with its original mounted cable-face datum.
"""
from profile import *
from functools import lru_cache
@lru_cache(maxsize=20000)
def arc(a,v,c):
 x,y=v;u=math.dist(a,v);w=math.dist(c,v)
 if min(u,w)<.025:return None
 d=((a[0]-x)/u,(a[1]-y)/u);e=((c[0]-x)/w,(c[1]-y)/w);angle=math.acos(min(1,max(-1,d[0]*e[0]+d[1]*e[1])));q=math.hypot(d[0]+e[0],d[1]+e[1]);
 if q<1e-5 or angle<.1:return None
 r=min(1.1,.445*min(u,w)*math.tan(angle/2));
 if r<1.09999:return None
 s=r/math.tan(angle/2);cx=x+(d[0]+e[0])/q*r/math.sin(angle/2);cy=y+(d[1]+e[1])/q*r/math.sin(angle/2);h=math.atan2(y+s*d[1]-cy,x+s*d[0]-cx);hh=math.atan2(y+s*e[1]-cy,x+s*e[0]-cx);diff=(hh-h+math.pi)%(2*math.pi)-math.pi;m=max(1,math.ceil(abs(diff)/.13));return (r,[(cx+r*math.cos(h+diff*j/m),cy+r*math.sin(h+diff*j/m)) for j in range(m+1)])
def geom(verts):
 arcs=[arc(verts[j-1],v,verts[(j+1)%len(verts)]) for j,v in enumerate(verts)]
 if not all(arcs):return None,None
 return Polygon([p for _,pp in arcs for p in pp]),[(*v,arc0[0]) for v,arc0 in zip(verts,arcs)]
def variants(v):
 for i in range(len(v)):
  rot=v[i:]+v[:i];a,p,q,c=rot[-1],rot[0],rot[1],rot[2];yield rot[1:];dx,dy=p[0]-a[0],p[1]-a[1];ex,ey=c[0]-q[0],c[1]-q[1];det=dx*ey-dy*ex
  if abs(det)>1e-6:
   t=((q[0]-a[0])*ey-(q[1]-a[1])*ex)/det;z=(round(a[0]+t*dx,6),round(a[1]+t*dy,6));
   if max(math.dist(z,p),math.dist(z,q))<20:yield [z,*rot[2:]]
def run(src,guide,dst,out,target):
 b=k.LoadBoard(str(src));jack=b.FindFootprintByReference('J201');base,need=masks(b,jack.GetX()/1e6+16.35);spec=json.loads(guide.read_text());v=[tuple(row[:2]) for row in spec['nodes']];bounds=box(spec['bounds'][0]-.0001,spec['bounds'][1]-.0001,spec['bounds'][2]+.0001,spec['bounds'][3]+.0001);stable=None;seq=[]
 while len(v)>target:
  best=None
  for w in variants(v):
   g,nodes=geom(w)
   if g is None or not g.is_valid or not bounds.covers(g):continue
   # Rounded source support only, not holes or buried connector faces.
   lost=need.difference(g).area
   score=(round(lost,6),g.area+1.5*g.length)
   if best is None or score<best[0]:best=(score,w,nodes,g)
  if best is None:break
  sc,v,nodes,g=best;seq.append([len(v),g.area,g.length,sc[0]]);
  if sc[0]<=1e-6:stable=(v,nodes)
 if stable is None:raise ValueError(seq[-1:]);
 v,nodes=stable;corner(b,nodes);poly=k.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(poly,False) and poly.OutlineCount()==1;g=region(poly);lost=need.difference(g).area;print('area',g.area,'perimeter',g.length,'lost',lost,'n',len(nodes),flush=True);out.write_text(json.dumps(dict(source=hashlib.sha256(src.read_bytes()).hexdigest(),guide=hashlib.sha256(guide.read_bytes()).hexdigest(),consolidation=seq,nodes=nodes,area=g.area,perimeter=g.length,lost=lost,bounds=g.bounds),indent=1)+'\n');assert lost<.00012 and g.buffer(-3).geom_type=='Polygon';b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(dst),b)
if __name__=='__main__':run(*map(Path,sys.argv[1:5]),int(sys.argv[5]))
