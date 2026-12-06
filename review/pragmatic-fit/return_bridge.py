"""Local applied ECO. Move two digital guard lines across the B-side USB pair on a middle signal layer, retaining its adjacent In4 GND. All writes to NEW output. Explicitly search native obstacles; refill/DRC/CAM mandatory afterwards."""
import sys,math,heapq,json
from pathlib import Path
import pcbnew as k
from shapely.geometry import box,Point,LineString,Polygon
from shapely.ops import unary_union
src,out=map(Path,sys.argv[1:3]);assert src!=out and not out.exists();b=k.LoadBoard(str(src));m=k.FromMM;layers=list(b.GetEnabledLayers().CuStack());xy=lambda p:tuple(i/1e6 for i in p);pt=lambda a:k.VECTOR2I(m(a[0]),m(a[1]));R=[]
def track(n,a,z,layer):
 t=k.PCB_TRACK(b);t.SetNet(b.FindNet(n));t.SetWidth(m(.20));t.SetLayer(layer);t.SetStart(pt(a));t.SetEnd(pt(z));b.Add(t)
def bridge(n,chain,finalx):
 # Ordered from the western retained trunk toward the existing east-side through via.
 obs={l:[] for l in layers};holes=[];pieces={};sensitive=[];window=box(160,140,180,160)
 for t in b.GetTracks():
  a,z=xy(t.GetStart()),xy(t.GetEnd());via=isinstance(t,k.PCB_VIA);g=Point(a) if via else LineString([a,z]);
  if not g.intersects(window):continue
  if t.GetNetname()==n and not via and t.GetLayer()==k.In4_Cu:pieces[frozenset((a,z))]=t
  if t.GetNetname().startswith(('USB','HDMI0','CRX','CTX','PCIE')) and t.GetNetname().endswith(('_N','_P')):sensitive.append(g)
  if via:holes.append(g.buffer(t.GetDrillValue()/2e6))
  if t.GetNetname()==n:continue
  if via:
   for l in layers:obs[l].append(g.buffer(t.GetWidth(l)/2e6))
  else:obs[t.GetLayer()].append(g.buffer(t.GetWidth()/2e6))
 for f in b.GetFootprints():
  for p in f.Pads():
   bb=p.GetBoundingBox();g=box(bb.GetLeft()/1e6,bb.GetTop()/1e6,bb.GetRight()/1e6,bb.GetBottom()/1e6)
   if not g.intersects(window):continue
   if p.GetDrillSize().x:holes.append(g) # stricter than actual bore
   if p.GetNetname()==n:continue
   for l in layers:
    if p.IsOnLayer(l):obs[l].append(g)
 holes=unary_union(holes);sense=unary_union(sensitive);all_cu=unary_union([g for vals in obs.values() for g in vals]);start=chain[-1];sites={};in4=unary_union(obs[k.In4_Cu]).buffer(.35);x1,x2=chain[0][0],chain[1][0];assert chain[0][1]==chain[1][1] and x1<x2
 for ix in range(round(min(x2,finalx)*8),round(x1*8),-1):
  w=(ix/8,chain[0][1]);
  for oy in [0]+[sgn*dy for dy in range(1,25) for sgn in (-1,1)]:
   dest=(w[0],w[1]+oy/8);p=Point(dest)
   if all_cu.distance(p)>.56 and holes.distance(p)>.60 and sense.distance(p)>1.0 and not in4.intersects(LineString([w,dest])) and (not oy or sense.distance(LineString([w,dest]))>.8):sites[dest]=w
 assert sites,(n,'no clear bore')
 # Local octilinear-grid search. Prefer middle Cu to preserve outer reference. Via at east landing already exists.
 for l in (k.In2_Cu,k.In3_Cu):
  no=unary_union(obs[l]).buffer(.35);x,y=map(lambda v:round(8*v),start);S=(x,y);targets={(round(x*8),round(y*8))for x,y in sites};q=[(0.,S)];cost={S:0};prev={};closed=set();end=None
  while q:
   val,u=heapq.heappop(q)
   if u in closed:continue
   closed.add(u)
   if u in targets:end=u;break
   for dx,dy in [(1,0),(-1,0),(0,-1),(0,1),(1,1),(1,-1),(-1,1),(-1,-1)]:
    v=(u[0]+dx,u[1]+dy)
    if v in closed or not (min(x1*8,S[0])-3<=v[0]<=S[0]+18 and S[1]-52<=v[1]<=S[1]+52):continue
    ncost=cost[u]+math.hypot(dx,dy)
    if ncost>=cost.get(v,1e6):continue
    if no.intersects(LineString([(u[0]/8,u[1]/8),(v[0]/8,v[1]/8)])):continue
    cost[v]=ncost;prev[v]=u;heapq.heappush(q,(ncost+min(math.dist(v,c)for c in targets),v))
  if end:break
 assert end,n
 nodes=[end];
 while nodes[-1]!=S:nodes.append(prev[nodes[-1]])
 dirs=[];path=[]
 for i,p in enumerate(nodes):
  if i:
   d=(p[0]-nodes[i-1][0],p[1]-nodes[i-1][1]);
   if dirs and dirs[-1]!=d:path.append(nodes[i-1])
   dirs.append(d)
  else:path.append(p)
 path.append(S);path=[(x/8,y/8)for x,y in path];dest=path[0];smooth=[dest];i=0
 while i<len(path)-1:
  a=path[i];found=False
  for j in range(len(path)-1,i,-1):
   z=path[j];dx=z[0]-a[0];dy=z[1]-a[1];dd=min(abs(dx),abs(dy));sx=math.copysign(dd,dx);sy=math.copysign(dd,dy)
   for corner in ((z[0]-sx,z[1]-sy),(a[0]+sx,a[1]+sy)):
    if not no.intersects(LineString([a,corner,z])):
     if corner not in (a,z):smooth.append(corner)
     smooth.append(z);i=j;found=True;break
   if found:break
  assert found
 path=smooth;
 for a,z in zip(chain,chain[1:]):b.Remove(pieces[frozenset((a,z))]);
 west=sites[dest];track(n,chain[0],west,k.In4_Cu)
 if west!=dest:track(n,west,dest,k.In4_Cu)
 for a,z in zip(path,path[1:]):track(n,a,z,l)
 v=k.PCB_VIA(b);v.SetPosition(pt(dest));v.SetViaType(k.VIATYPE_THROUGH);v.SetLayerPair(k.F_Cu,k.B_Cu);v.SetWidth(m(.60));v.SetDrill(m(.30));v.SetNet(b.FindNet(n));b.Add(v);R.append(dict(net=n,mid_layer=b.GetLayerName(l),existing_via=start,new_via=dest,mid_points=path))
bridge('G9_CORE_ON',[(164.875,146.125),(172.125,146.125),(174.625,148.625),(175.625,148.625)],172.0)
bridge('G9_WARN_OK',[(164.375,154.125),(171.25,154.125),(171.5,153.875),(171.625,153.875),(171.875,153.625),(177.25,153.625)],171.125)
for z in b.Zones():z.UnFill()
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(out),b);print(json.dumps(R,indent=1))
