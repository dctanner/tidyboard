"""Place actual exact95 rigid cells, retain intact local copper, planes and process flags. Never stretch a launch or approximate a missing rail with a ratline. Output unverified engineering checkpoint."""
import sys,math,collections,json,hashlib,os
from pathlib import Path
from cells import k,xy,get,S,SHA,ROOT,D
from stack import stack
from scipy.spatial import cKDTree
sys.path.insert(0,str(ROOT/'manufacturing/viable'));from local import corner
from clearance import box
V=lambda pos:k.VECTOR2I(*(round(v*1e6) for v in pos));N=lambda t:t.m_Uuid.AsString()
W,H,X,Y=80,88,100,100
class Index:
 def __init__(self,layers):self.tab=collections.defaultdict(list);self.layers=layers
 def shapes(self,t):return [(l,t.GetEffectiveShape(l)) for l in self.layers if t.IsOnLayer(l)]
 def keys(self,s,l,g=0):
  r=s.BBox();return [(l,i,j) for i,j in box(r.GetLeft()/1e6-g,r.GetTop()/1e6-g,r.GetRight()/1e6+g,r.GetBottom()/1e6+g)]
 def insert(self,t,group):
  for l,s in self.shapes(t):
   key=(t.GetNetname(),group,s)
   for ij in self.keys(s,l):self.tab[ij].append(key)
 def collision(self,t,group,g=.2):
  for l,s in self.shapes(t):
   seen=set()
   for ij in self.keys(s,l,g):
    for net,other,h in self.tab[ij]:
     if (net and net==t.GetNetname()) or (group is not None and group==other) or id(h) in seen:continue
     seen.add(id(h));
     if s.Collide(h,round(g*1e6)-20):return True
  return False

def inside(x,y,m):
 if m>=2.5:return X+m<=x<=X+W-m and Y+m<=y<=Y+H-m
 return math.hypot(max(X+2.5-x,0,x-(X+W-2.5)),max(Y+2.5-y,0,y-(Y+H-2.5)))<=2.5-m

def run(poses,dst):
 txt=S.read_text();assert hashlib.sha256(S.read_bytes()).hexdigest()==SHA and S.resolve()!=dst.resolve();assert W*H<=7125 and W*H-(4-math.pi)*2.5**2<=7120.967;dst.write_text(stack(txt));b=k.LoadBoard(str(dst));assert b.GetCopperLayerCount()==8;gs=get();offset=json.loads(poses.with_suffix('.offset').read_text());poses={n:(float(x)+X,float(y)+Y,int(q)) for n,x,y,q in (l.split() for l in poses.read_text().splitlines())};gn={r:g for g,e in gs.items() for r in e['refs']};
 for r,(dx,dy) in offset.items():
  g=gn[r];x,y,q=poses[g];gs['local-'+r]={'origin':gs[g]['origin']};poses['local-'+r]=(x+dx,y+dy,q);gn[r]='local-'+r
 
 def trans(t,g):
  op=V(gs[g]['origin']);x,y,q=poses[g];t.Rotate(op,k.EDA_ANGLE(-90*q,k.DEGREES_T));t.Move(V((x,y))-op)
 pts=[];nets=collections.defaultdict(list);groups=[]
 for f in b.GetFootprints():
  g=gn[f.GetReference()];
  for p in f.Pads():groups.append(g);nets[p.GetNetname()].append(len(pts));pts.append(xy(p.GetPosition()))
 glob=cKDTree(pts);nt={n:cKDTree([pts[i] for i in ii]) for n,ii in nets.items()};ng={n:{groups[i] for i in ii} for n,ii in nets.items()}
 def own(n,pos):
  if len(ng.get(n,[]))==1:return next(iter(ng[n]))
  d,i=glob.query(pos)
  if n in nt:
   dn,j=nt[n].query(pos)
   if dn<=max(2.3,min(7.,d+2)):return groups[nets[n][j]]
  return groups[i]
 kept=collections.Counter();denied=collections.Counter();width=lambda t:t.GetWidth(k.F_Cu) if isinstance(t,k.PCB_VIA) else t.GetWidth();idx=Index(list(b.GetEnabledLayers().CuStack()));
 for f in b.GetFootprints():
  g=gn[f.GetReference()];trans(f,g)
  for p in f.Pads():idx.insert(p,g)
 def remove(t):
  g=t.GetParentGroup()
  if g:g.RemoveItem(t)
  b.Remove(t);t.thisown=False
 for t in sorted(list(b.GetTracks()),key=lambda t:(not isinstance(t,k.PCB_VIA),-width(t),N(t))):
  a=xy(t.GetStart());c=xy(t.GetEnd());n=t.GetNetname();g=own(n,a);h=own(n,c);cl=t.GetClass()
  if g!=h:denied['cut at cell boundary']+=1;remove(t);continue
  trans(t,g);bb=t.GetBoundingBox();
  if not all(inside(x/1e6,y/1e6,.25) for x in [bb.GetLeft(),bb.GetRight()] for y in [bb.GetTop(),bb.GetBottom()]):denied['outside edge setback']+=1;remove(t);continue
  if idx.collision(t,g):denied['different-cell copper interference']+=1;remove(t);continue
  idx.insert(t,g);kept[cl]+=1
 for z in b.Zones():
  bb=z.Outline().BBox();center=xy(bb.Centre());
  if bb.GetWidth()>90e6 and z.GetNetname()=='GND':
   o=z.Outline();o.RemoveAllContours();o.NewOutline();
   for x,y in [(X,Y),(X+W,Y),(X+W,Y+H),(X,Y+H)]:o.Append(V((x,y)))
  else:
   g=own(z.GetNetname() or None,center);trans(z,g)
 for d in b.GetDrawings():
  if d.GetLayer()!=k.Edge_Cuts:trans(d,own(None,xy(d.GetPosition())))
 corner(b,[(X,Y,2.5),(X+W,Y,2.5),(X+W,Y+H,2.5),(X,Y+H,2.5)]);b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(dst),b);return {'source_sha256':SHA,'result_sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'poses_file':str(poses),'kept_local_geometry':kept,'requires_reroute':denied,'area_analytic_mm2':W*H-(4-math.pi)*2.5**2}
if __name__=='__main__':
 result=run(*map(Path,sys.argv[1:3]));result.pop('poses_file');Path(sys.argv[3]).write_text(json.dumps(result,indent=1)+'\n')
