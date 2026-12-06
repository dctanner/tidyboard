"""Route an auxiliary regulated +5V lead between *existing* unequal-potential
through lands, not another via or ideal electrode. Search only top/bottom/signal
In2, respect actual foreign metal and field/sensitive keepouts. Independent gates.
"""
import pcbnew as k,sys,gzip,json,math,heapq,hashlib,uuid
from pathlib import Path
import numpy as np,shapely as s
from shapely import box,LineString,Point,Polygon,STRtree,union_all
B,P,O=map(Path,sys.argv[1:4]); b=k.LoadBoard(str(B));p=json.load(open(P));F=p['regulated_sheet_mV_relative_to_U500'];net='+5V';xy=lambda q:tuple(i/1e6 for i in q);vv=[xy(t.GetPosition())for t in b.GetTracks() if isinstance(t,k.PCB_VIA) and t.GetNetname()==net];
def voltage(q):
 rr=[F[h] for l in [0,2,3,5] if (h:=f'_sheet:{l}:{q[0]:.6f}:{q[1]:.6f}') in F];return np.mean(rr) if rr else None
start=(130.77,141.51); land=[q for q in vv if q[0]>134 and math.dist(q,start)<15 and voltage(q)!=None and voltage(q)-voltage(start)>7.];assert start in vv and land
L=[k.B_Cu,k.In2_Cu,k.F_Cu];support=[];output=[];area=box(125,132,146,151.5);loops='U101 U201 U301 U500 U510 U802 U900 U905 Q101 Q102 Q201 Q202 Q301 Q900 L101 L510 F201 F500 R105 R116 R201'.split();window=[]
def poly(ps):
 pp=[]
 for i in range(ps.OutlineCount()):
  ring=ps.COutline(i);p=[xy(q)for q in ring.CPoints()];
  if len(p)>2:pp.append(Polygon(p,[[xy(q) for q in ps.CHole(i,j).CPoints()] for j in range(ps.HoleCount(i))]).buffer(0))
 return union_all(pp)
def geom(o,l):
 ps=k.SHAPE_POLY_SET();o.TransformShapeToPolygon(ps,l,0,3000,k.ERROR_OUTSIDE);return poly(ps)
for l in L:
 obs=[]
 for f in b.GetFootprints():
  if f.GetReference() in loops:
   bb=f.GetBoundingBox(False,False);obs.append(box(*[u/1e6 for u in (bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())]).buffer(.20))
 for t in [*b.GetTracks(),*b.GetPads()]:
  if t.GetNetname()==net:continue
  prot=t.GetNetname().startswith(('HDMI0_','USB','PCIE','CRX','CTX','S_ISP','S_ISN','G9_REF','G9_DELAY'));native=t.GetLayer() if not isinstance(t,k.PAD) else t.GetParentFootprint().GetLayer();
  if t.IsOnLayer(l) or prot:
   g=geom(t,l if t.IsOnLayer(l) else native)
   if g.intersects(area):obs.append(g.buffer(.48 if prot else .005))
 for z in b.Zones():
  if not z.IsOnLayer(l):continue
  if z.GetIsRuleArea():obs.append(poly(z.Outline()).buffer(.1))
  elif z.GetNetname() not in (net,'GND') or (z.GetNetname()=='GND' and l not in (k.F_Cu,k.B_Cu)):obs.append(poly(z.GetFilledPolysList(l)))
 tree=STRtree([o for o in obs if not o.is_empty and o.intersects(area)]); pitch=.22;nx,ny=98,92;x0,y0=125,131.5;grid=[(x0+i*pitch,y0+j*pitch) for i in range(nx)for j in range(ny)];ps=s.points(grid);radii=[.9,.65,.45]
 for width in radii:
  clear=width/2+.21;bad=set(tree.query(ps,predicate='dwithin',distance=clear+.003)[0].tolist());
  def connectors(q):
   ids=[];cx,cy=(round((q[0]-x0)/pitch),round((q[1]-y0)/pitch))
   for i in range(max(0,cx-5),min(nx,cx+6)):
    for j in range(max(0,cy-5),min(ny,cy+6)):
     u=i*ny+j
     if u not in bad and not tree.query(LineString([q,grid[u]]),predicate='dwithin',distance=clear).size:ids.append(u)
   return ids
  ends={};en={}
  for q in land:
   for u in connectors(q):ends.setdefault(u,[]).append(q)
  par={};ds={i:math.dist(start,grid[i])for i in connectors(start)};heap=[(d,i)for i,d in ds.items()];heapq.heapify(heap);sol=[]
  while heap:
   d,i=heapq.heappop(heap)
   if d>ds[i]+1e-9:continue
   if i in ends:
    for q in ends[i]:
     n=d+math.dist(grid[i],q);score=(voltage(q)-voltage(start))/(.0035+.00095*n/width*(2.3 if l==k.In2_Cu else 1));sol.append((score,i,q))
   ix,iy=divmod(i,ny)
   for dx,dy in [(-1,0),(1,0),(0,-1),(0,1),(1,1),(-1,-1),(-1,1),(1,-1)]:
    a,c=ix+dx,iy+dy;j=a*ny+c
    if a not in range(nx) or c not in range(ny) or j in bad:continue
    v=d+pitch*math.hypot(dx,dy)
    if v>=ds.get(j,1e5)-1e-9:continue
    if tree.query(LineString([grid[i],grid[j]]),predicate='dwithin',distance=clear).size:continue
    par[j]=i;ds[j]=v;heapq.heappush(heap,(v,j))
  if not sol:continue
  score,i,q=max(sol);path=[q,grid[i]]
  while i in par:i=par[i];path.append(grid[i])
  path.append(start);path.reverse();simp=[path[0]];idx=0
  while idx+1<len(path):
   nxt=next(j for j in range(len(path)-1,idx,-1) if not tree.query(LineString([path[idx],path[j]]),predicate='dwithin',distance=clear).size);simp.append(path[nxt]);idx=nxt
  output.append((float(score),l,width,simp,float(voltage(q)-voltage(start))));print('legal',output[-1],flush=True)
if not output:raise SystemExit('no legal existing-landing path')
_,l,w,path,grad=max(output);assert len(path)>1
for j,(x,y) in enumerate(zip(path,path[1:])):
 t=k.PCB_TRACK(b);t.SetNet(b.FindNet(net));t.SetLayer(l);t.SetWidth(round(w*1e6));to=lambda p:k.VECTOR2I(*[round(n*1e6) for n in p]);t.SetStart(to(x));t.SetEnd(to(y));t.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,str(('six crossfeed',l,w,x,y))))));b.Add(t);t.SetNet(b.FindNet(net))
k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(O),b);O.with_name('crossfeed.json').write_text(json.dumps(dict(input=hashlib.sha256(B.read_bytes()).hexdigest(),net=net,layer=l,width=w,path=path,estimated_field_difference_mV=grad,result=hashlib.sha256(O.read_bytes()).hexdigest()),indent=2)+'\n')
