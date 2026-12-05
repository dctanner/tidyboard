"""Edit only attacked UUIDs/pads of the connected exchange. Units mm. KiCad 10.
No via substitutions, plane-only return, automatic layer changes or net aliases.
"""
from pathlib import Path
import argparse,math,json,sys,uuid,hashlib
import pcbnew as k
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'hardware/tidyboard/tools'))
from clearance import Index
V=lambda p:k.VECTOR2I(*(round(i*1e6) for i in p)); M=lambda p:tuple(i/1e6 for i in p)
def uid(s):return k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'tidyboard-viable:'+s)))
def drop(b,t):b.Remove(t);t.thisown=False

def corner(b,vertices):
 for t in list(b.GetDrawings()):
  if t.GetLayer()==k.Edge_Cuts:drop(b,t)
 ends=[]
 for j,(x,y,r) in enumerate(vertices):
  a=vertices[j-1];c=vertices[(j+1)%len(vertices)];da=math.dist((x,y),a[:2]);dc=math.dist((x,y),c[:2]);u=[(a[0]-x)/da,(a[1]-y)/da];v=[(c[0]-x)/dc,(c[1]-y)/dc];ang=math.acos(min(1,max(-1,sum(i*j for i,j in zip(u,v)))));s=r/math.tan(ang/2);bis=[u[0]+v[0],u[1]+v[1]];q=math.hypot(*bis);o=(x+bis[0]/q*r/math.sin(ang/2),y+bis[1]/q*r/math.sin(ang/2));ends.append(((x+s*u[0],y+s*u[1]),(o[0]-bis[0]*r/q,o[1]-bis[1]*r/q),(x+s*v[0],y+s*v[1])))
 for j,(a,m,c) in enumerate(ends):
  for typ in ['arc','line']:
   t=k.PCB_SHAPE(b);t.SetUuid(uid('outline:'+str(j)+typ));t.SetLayer(k.Edge_Cuts);t.SetWidth(50000)
   if typ=='arc':t.SetShape(k.SHAPE_T_ARC);t.SetArcGeometry(V(a),V(m),V(c))
   else:t.SetShape(k.SHAPE_T_SEGMENT);t.SetStart(V(c));t.SetEnd(V(ends[(j+1)%len(ends)][0]))
   b.Add(t)

def apply(src,dst,cfg):
 b=k.LoadBoard(str(src));assert b.GetCopperLayerCount()==6;fs=b.FindFootprintByReference
 assert M(fs('J611').GetPosition())==(180.332,76.54) or abs(M(fs('J611').GetPosition())[0]-180.3)<.1
 from collections import Counter
 ids={t.m_Uuid.AsString()[:8]:t for t in b.GetTracks()};counts=Counter(t.m_Uuid.AsString()[:8] for t in b.GetTracks());jobs=[];report=[];moves={};fuse=cfg.get('fuse');jack=cfg.get('jack');old={}
 def cut(ids0,n=None):
  for key in ids0.split():
   assert counts[key]==1,key
   t=ids[key];assert t.GetClass()=='PCB_TRACK' and (n is None or t.GetNetname()==n);drop(b,t)
 def move(r,p):
  f=fs(r);old[r]={M(pd.GetPosition()):pd for pd in f.Pads()};x,y,deg,*flip=p
  if flip and flip[0]:f.Flip(f.GetPosition(),k.FLIP_DIRECTION_TOP_BOTTOM)
  f.Rotate(f.GetPosition(),k.EDA_ANGLE(deg,k.DEGREES_T));f.SetPosition(V((x,y)));moves[r]=p
 for r,p in cfg.get('posts',{}).items():move(r,[*p,0])
 if fuse:move('F201',fuse)
 if jack:move('J201',jack)
 def land(p):return next((M(d[p].GetPosition()) for d in old.values() if p in d),p)
 def replace(key):
  t=ids[key];n=t.GetNetname();l=t.GetLayer();w=t.GetWidth()/1e6;a,c=M(t.GetStart()),M(t.GetEnd());cut(key,n);jobs.append((key,n,l,w,land(a),land(c)))
 for key in ('56960e5d ae67e017 5f94743f a4317c29 2f43ae46'.split() if fuse else []):replace(key)
 if fuse or jack:replace('446c9313')
 if jack:
  for key in ['a6f62dcb','02109849']:replace(key)
 if (fuse or jack) and cfg.get('return','reroute')!='retain':
  cut('3d22c5f6 4237e2e6 9438ce84 9654159a b2afd926 b75b6663 e4ce0b6b','GND');jobs.append(('wide-return','GND',k.B_Cu,6.,(204.,167.),(181.28,196.5)))
 cut('62059d44 71549fca 8ec68924 cfa85422','/battery/CHARGE_BAT');jobs.append(('charge-short','/battery/CHARGE_BAT',k.F_Cu,1.05,(208.7,125.762499),(211.0375,137.462499)))
 if cfg.get('swap'):
  # Q202.3 and J301.2 are plated. Interchange whole independent outer returns,
  # including their own full-gauge launches; do not sum them as one 9-mm trace.
  cut('3989ef5d d1b1be8b 9c58bcb3 5f4729a6 7ebaf15c 0cd36bbe','GND')
  jobs=[(*j[:2],k.F_Cu,*j[3:]) if j[0]=='wide-return' else j for j in jobs];jobs.extend([(key,'GND',l,w,a,c) for key,l,w,a,c in [('broad-neck',k.F_Cu,2.2,(202.,166.),(204.,167.)),('thin-neck',k.B_Cu,2.1,(202.,166.),(204.,167.)),('thin-return',k.B_Cu,3.,(204.,167.),(180.28,196.5)),('pad-land',k.F_Cu,2.1,(181.28,196.5),(180.28,196.5))]])
 if 'outline' in cfg:corner(b,cfg['outline'])
 ix=Index(b)
 for key,n,l,w,a,c in sorted(jobs,key=lambda j:(j[0]=='wide-return' and cfg.get('last',False),-j[3])):
  if key=='446c9313' and cfg.get('rawpos_top'):l=k.F_Cu # both through-plated power landings
  if a==c:raise ValueError(key)
  points=cfg.get('via_points',{}).get(key,[]);route=[a]
  for end in [*points,c]:
   start=route[-1];end=tuple(end)
   if ix.clear(n,l,w,start,end):p=[start,end]
   else:
    if not all(ix.clear(n,l,w,z,z) for z in (start,end)):raise ValueError(('terminal obstructed',key,n,start,end))
    for step,margin in [(1,27),(.5,19),(.25,8)]:
     try:p=ix.path(n,l,w,start,end,step,margin);break
     except ValueError:pass
    else:raise ValueError(('no path',key,n,start,end))
   route+=p[1:]
  for j,(p,q) in enumerate(zip(route,route[1:])):
   t=k.PCB_TRACK(b);t.SetUuid(uid(f'{key}:{j}'));t.SetNetCode(b.FindNet(n).GetNetCode());t.SetLayer(l);t.SetWidth(round(w*1e6));t.SetStart(V(p));t.SetEnd(V(q));b.Add(t);ix.insert(t)
  report.append(dict(key=key,net=n,layer=k.LayerName(l),width=w,route=route));print(key,len(route),flush=True)
 b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(dst),b);return dict(source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),sha256=hashlib.sha256(dst.read_bytes()).hexdigest(),moves=moves,paths=report,config=cfg)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('source',type=Path);ap.add_argument('output',type=Path);ap.add_argument('config',type=Path);ap.add_argument('report',type=Path);a=ap.parse_args();assert a.source.resolve()!=a.output.resolve();a.report.write_text(json.dumps(apply(a.source,a.output,json.loads(a.config.read_text())),indent=1)+'\n')
