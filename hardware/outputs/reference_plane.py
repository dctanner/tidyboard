"""Keep L2 a ground reference. Move through-via-bounded route segments as a group.
Router input was four-layer; all SMT pads are front-side and vias span all four.
The saved-board DRC/opens check is mandatory after remapping layers.
"""
import pcbnew as k,collections,math

def segdist(a,b,c,d):
 def cross(a,b,p):return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
 def pt(a,b,p):
  u,v=b[0]-a[0],b[1]-a[1]; x,y=p[0]-a[0],p[1]-a[1];t=min(1,max(0,(x*u+y*v)/(u*u+v*v))) if u*u+v*v else 0;return math.hypot(x-t*u,y-t*v)
 if cross(a,b,c)*cross(a,b,d)<0 and cross(c,d,a)*cross(c,d,b)<0:return 0
 return min(pt(a,b,c),pt(a,b,d),pt(c,d,a),pt(c,d,b))
def reserve(b):
 tracks=[t for t in b.GetTracks() if not isinstance(t,k.PCB_VIA) and t.GetLayer()!=k.F_Cu]; non=[]
 for t in tracks:
  if t.GetNetname()=='GND':t.SetLayer(k.In1_Cu)
  else: non.append(t)
 def xy(p):return (k.ToMM(p.x),k.ToMM(p.y))
 geom=[(xy(t.GetStart()),xy(t.GetEnd()),k.ToMM(t.GetWidth())/2,t.GetNetname(),t.GetLayer()) for t in non]
 parent=list(range(len(non)))
 def root(i):
  while i!=parent[i]:parent[i]=parent[parent[i]];i=parent[i]
  return i
 for i,(a,b,r,n,l) in enumerate(geom):
  for j,(c,d,s,h,k1) in enumerate(geom[:i]):
   if n==h and l==k1 and segdist(a,b,c,d)<r+s+.000001:parent[root(i)]=root(j)
 adj=collections.defaultdict(set)
 for i,(a,b,r,n,l) in enumerate(geom):
  for j,(c,d,s,h,k1) in enumerate(geom[:i]):
   if n!=h and segdist(a,b,c,d)<r+s+.149995:adj[root(i)].add(root(j));adj[root(j)].add(root(i))
 colors={}
 for i in range(len(non)):
  i=root(i)
  if i in colors:continue
  colors[i]=int(non[i].GetLayer()==k.In2_Cu);q=[i]
  while q:
   v=q.pop()
   for z in adj[v]:
    if z not in colors:colors[z]=1-colors[v];q.append(z)
    else:assert colors[z]!=colors[v], 'route cannot reserve ground layer; reroute and recheck'
 for i,t in enumerate(non):t.SetLayer((k.B_Cu,k.In2_Cu)[colors[root(i)]])
