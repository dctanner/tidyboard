"""Route the new labeled networks only. Read source board via SOURCE, write project board. Unroutable tasks are explicit in route.json."""
from geometry import *
import os,json,ctypes,collections,itertools,math,sys,time
from PIL import Image,ImageDraw
W=Path(os.environ['TMPDIR']).parent;A=Path(project);b=k.LoadBoard(os.getenv('SOURCE',str(W/'cluster.kicad_pcb')));F={f.GetReference():f for f in b.GetFootprints()};
for ref,p in parts.items():F[ref].SetField('MPN',p['mpn']);F[ref].GetField('MPN').SetVisible(False);F[ref].SetValue(p['val'])
S=float(os.getenv('PITCH','.065'));x0,y0=97.75,100.85;X=int((186.13-x0)/S);Y=int((193.25-y0)/S);L=[2,6,8,0]+([4,10] if os.getenv('RELIEF') else []);N=X*Y; region=s.box(x0-.7,y0-.7,x0+X*S+.7,y0+Y*S+.7);obs=copper(b,region,True)
from fanout import plan
fpins=[('U1000',z.GetNumber()) for z in F['U1000'].Pads() if z.GetNetname() not in ('+3V3','GND')]+[('U1002',str(i)) for i in [1,4,14,16]]+[('CN1','25')]+[('J105',q) for q in ['1','2','3','6']]+[(r,str(i)) for r,pp in {'U1001':[1,4,6],'U1003':[5],'U1004':[1,3,4,5,6],'U1005':[1,3,4,5]}.items() for i in pp];fan=plan(b,obs,fpins,None) if os.getenv('FAN') else {};fan_entry={v[0]:F[name.split('.')[0]].GetLayer() for name,v in fan.items()};obs=copper(b,region,True) if fan else obs;route_net={p.GetNetname() for r in parts for p in F[r].Pads() if p.GetNetname() and not p.GetNetname().startswith('unconnected')};route_net.discard('GND') if not os.getenv('GROUND') else None; active=sorted(route_net); obs_reg=collections.defaultdict(lambda:collections.defaultdict(list));
if os.getenv('RELIEF'):
 # Limit reference-layer relief to short heavily penalized stitching jumps; prohibit projection of critical USB/TMDS/PCIe and Kelvin copper/launches on either side.
 for side,ref in [(0,4),(2,10)]:
  obs[ref].extend((g.buffer(.60),'!reference guard') for g,n in obs[side] if any(q in n.upper() for q in ['USB','HDMI','PCIE','S_ISP','S_ISN','OTG','SSTX','SSRX']))
for l,objs in obs.items():
 for g,n in objs:
  if n.startswith('FILL:'):continue # native repour; never edit the zone boundaries
  obs_reg[n if n in active else '*'][l].append(g)

def grid(p):return (int(round((p[0]-x0)/S)),int(round((p[1]-y0)/S)))
def point(x,y):return (round(x0+x*S,6),round(y0+y*S,6))
def ras(gg,m):
 im=Image.new('L',(X,Y),0);d=ImageDraw.Draw(im)
 if gg:
  g=s.union_all(s.buffer(gg,m,quad_segs=6));
  def gen(g):
   if g.geom_type=='Polygon':yield g
   elif hasattr(g,'geoms'):
    for z in g.geoms:yield from gen(z)
  for p in gen(g):
   if p.is_empty:continue
   d.polygon([grid(z) for z in p.exterior.coords],fill=1)
   for h in p.interiors:d.polygon([grid(z) for z in h.coords],fill=0)
 return np.asarray(im).copy()
fine=bool(os.getenv('FINE'));rad=.2 if fine else .25;hole=.1 if fine else .125;gap=.165 if fine else .205
if fine:
 group=next((g for g in b.Groups() if g.GetName()=='Audio bounded repair 20000'),None)
 if group is None:group=k.PCB_GROUP(b);group.SetName('Audio bounded repair 20000');b.Add(group)
new_obs=collections.defaultdict(lambda:collections.defaultdict(list));barriers={};drills=ras(obs_reg['*']['drill'],hole+.25+.045);static={};
# Each search excludes only its own net. Actual barrel spans six foils, independent of the four allowed signal layers.
maskcache={};conncache={}
def masks(net,width):
 if (net,width,counter) in maskcache:return maskcache[(net,width,counter)]
 maskcache.clear()
 key=(net,width);ig=[n for n in obs_reg if n!=net];tc=gap+width/2+(.018 if fine else .042);vc=gap+rad+(.028 if fine else .07)
 for n in ig:
  if (n,width) not in static: static[n,width]=np.stack([ras(obs_reg[n][l],tc) for l in L]);
  if n not in barriers:barriers[n]=ras(sum([obs_reg[n][l] for l in ls],[]),vc)
 mask=np.bitwise_or.reduce([static[n,width] for n in ig]);via=np.bitwise_or.reduce([barriers[n] for n in ig]+[drills]);
 for n,ob in new_obs.items():
  if n!=net:
   for j,l in enumerate(L):mask[j]|=ras(ob[l],tc)
   via|=ras(sum([ob[l] for l in ls],[]),vc)
  else:via|=ras(ob['drill'],hole+.25+.04)
 via[:,int((186.72-.50-rad-x0)/S):]=1;maskcache[(net,width,counter)]=(mask,via);return mask,via
engine=ctypes.CDLL(str(W/'search.so')).path;engine.argtypes=[ctypes.c_int]*3+[ctypes.c_void_p]*2+[ctypes.c_int]*2+[ctypes.c_void_p,ctypes.c_int];engine.restype=ctypes.c_int
log=[];miss=[];counter=int(os.getenv('OFFSET','0'))

def components(mask,via):
 from scipy.ndimage import label
 tag=id(mask)
 if tag in conncache:return conncache[tag][1]
 conncache.clear();pp=[];off=0;clear=via==0
 for m in mask:
  lab,c=label(1-m);lab[lab!=0]+=off;pp.append(lab);off+=c
 par=np.arange(off+1)
 def root(x):
  while x!=par[x]:par[x]=par[par[x]];x=par[x]
  return x
 # At a legal barrel's center every routing layer is clear (same-net exemptions may make one dirty in the raster).
 for i in range(1,len(pp)):
  for x,y in np.unique(np.stack([pp[0][clear],pp[i][clear]],axis=1),axis=0):
   if x and y:par[root(x)]=root(y)
 val=np.array([root(i) for i in range(off+1)]);ret=np.stack([val[q] for q in pp]);conncache[tag]=mask,ret;return ret
def ident(ob):return ob.m_Uuid.AsString()
def pt(r,p):
 if (key:=r+'.'+str(p)) in fan:return fan[key]
 ob=next(z for z in F[r].Pads() if z.GetNumber()==str(p));return xy(ob.GetPosition()),(2 if F[r].IsFlipped() else 0),ob.GetNetname(),r+'.'+str(p)
trees={l:s.STRtree([g for g,n in obs[l]]) for l in L}
def connect(a,d,w):
 global counter
 pos,l,n,aid=a;ep,el,en,eid=d;assert en==n,(a,d);mask,via=masks(n,w);sx,sy=grid(pos);ex,ey=grid(ep);lm=L.index(l);em=L.index(el);src=lm*N+sy*X+sx;dst=em*N+ey*X+ex
 if not(0<sx<X-1 and 0<sy<Y-1 and 0<ex<X-1 and 0<ey<Y-1):raise ValueError((a,d))
 def walkable(a,b,mm):
  x,y=a;dx,dy=b[0]-x,b[1]-y;nn=max(abs(dx),abs(dy))*2
  if not nn:return True
  ts=np.arange(nn+1)/nn;xx=np.rint(x+dx*ts).astype(int);yy=np.rint(y+dy*ts).astype(int);return not mm[yy,xx].any()
 def escapes(exact,layer):
  j=L.index(layer);ix,iy=grid(exact);opts=[];nt=[g for name,xx in new_obs.items() if name!=n for g in xx[layer]];ntree=s.STRtree(nt)
  for dx,dy in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,1),(1,-1),(-1,-1)]:
   for dd in [0,.18,.36,.55,.78,.98,1.20,1.45,1.7,2.0,2.4,2.9]:
    mid=(exact[0]+dx*dd,exact[1]+dy*dd);xx,yy=grid(mid)
    if not(0<xx<X-1 and 0<yy<Y-1) or mask[j,yy,xx]:continue
    pp=[exact,mid,point(xx,yy)];gg=s.LineString(pp);hit=trees[layer].query(gg,predicate='dwithin',distance=(.235 if fine else .29998))
    if any(obs[layer][i][1]!=n and not obs[layer][i][1].startswith('FILL:') for i in hit) or len(ntree.query(gg,predicate='dwithin',distance=(.235 if fine else .29998))):continue
    if not opts or all(t[0]!=j*N+yy*X+xx for t in opts):opts.append((j*N+yy*X+xx,pp,dd));
    break
  return sorted(opts,key=lambda t:t[2])
 def layers(p,default):return [ll for ll in L if ll!=fan_entry[p]] if p in fan_entry else [default]
 starts=[o for ll in layers(pos,l) for o in escapes(pos,ll)];ends=[o for ll in layers(ep,el) for o in escapes(ep,ll)];out=np.empty(20000,dtype=np.int32);ok=0;sp=[];dp=[]
 cmap=components(mask,via).reshape(-1) if os.getenv('REPAIR') and starts and ends else None
 for st,sp,_ in starts:
  for de,dp,_ in ends:
   if cmap is not None and cmap[st]!=cmap[de]:continue
   ok=engine(X,Y,len(L),mask.ctypes.data,via.ctypes.data,st,de,out.ctypes.data,len(out));
   if ok>0:break
  if ok>0:break
 if ok<=0 and os.getenv('DIAG') and n in ('J105_WS','J105_CLK','/Audio/BTL_RAW_N','GPIO17'):
  from scipy.ndimage import label
  for ix,opts in [(lm,starts),(em,ends)]:
   lab,ct=label(1-mask[ix]);vs_rf=[]
   for st,pp,dd in opts:
    yy=(st%N)//X;xx=st%X;reg=lab==lab[yy,xx];vs_rf.append([point(xx,yy),int(reg.sum()),int(np.sum(reg&(via==0)))])
   print('DIAG',n,ix,vs_rf,flush=True)
 if ok<=0:miss.append([n,aid,eid,'no legal breakout start' if not starts else 'no legal breakout end' if not ends else 'no path',len(starts),len(ends),int((~via.astype(bool)).sum())]);print('MISS',miss[-1],flush=True);return
 seq=[(L[int(i)//N],(int(i)%X,int(i)%N//X)) for i in out[:ok]];tr=[];vs=[];le=0; groups=[(l,[xy0 for _,xy0 in pts]) for l,pts in itertools.groupby(seq,key=lambda v:v[0])]
 for ix,(ll,pts) in enumerate(groups):
  mm=mask[L.index(ll)];poly=[pts[0]];i=0
  while i<len(pts)-1:
   # Binary search on local visibility; independent KiCad DRC verifies all simplified segments.
   lo=i+1;hi=len(pts)-1
   while lo<hi:
    mid=(lo+hi+1)//2
    if walkable(pts[i],pts[mid],mm):lo=mid
    else:hi=mid-1
   i=lo;poly.append(pts[i]);
  p=[point(x,y) for x,y in poly];
  if ix==0:p=sp[:-1]+p
  if ix==len(groups)-1:p=p+dp[-2::-1]
  if ix>0:
   v=k.PCB_VIA(b);v.SetPosition(vec(p[0]));v.SetViaType(k.VIATYPE_THROUGH);v.SetWidth(int(rad*2e6));v.SetDrill(int(hole*2e6));v.SetNet(b.FindNet(n));v.SetUuid(k.KIID(uid('route-v%d'%counter)));counter+=1;b.Add(v);group.AddItem(v) if fine else None;g=s.Point(p[0]);[new_obs[n][layer].append(g.buffer(rad)) for layer in ls];new_obs[n]['drill'].append(g.buffer(hole));vs.append(p[0])
  for u,vv in zip(p,p[1:]):
   if u==vv:continue
   t=k.PCB_TRACK(b);t.SetLayer(ll);t.SetStart(vec(u));t.SetEnd(vec(vv));ww=(.15 if fine else .2) if ((ix==0 and (u in sp[:-1])) or (ix==len(groups)-1 and vv in dp[:-1])) else w;t.SetWidth(int(round(ww*1e6)));t.SetNet(b.FindNet(n));t.SetUuid(k.KIID(uid('route-t%d'%counter)));counter+=1;b.Add(t);group.AddItem(t) if fine else None;new_obs[n][ll].append(s.LineString([u,vv]).buffer(ww/2));le+=math.dist(u,vv);tr.append([ll,u,vv]);
 print('OK',n,aid,eid,round(le,1),len(vs),flush=True);log.append(dict(net=n,src=aid,dst=eid,width=w,length=round(le,4),vias=vs,tracks=tr))
if os.getenv('REPAIR'):
 from recover import close
 close(globals());sys.exit()
# Choose the closest existing +3V3 via (direct physical splice, not an unverified isolated island).
vs=[t for t in b.GetTracks() if isinstance(t,k.PCB_VIA) and t.GetNetname()=='+3V3'];t=min(vs,key=lambda t:math.dist(xy(t.GetPosition()),pt('U1002',7)[0])); supply=(xy(t.GetPosition()),6,'+3V3','retained +3V3 barrel');
extra={'GPIO18':((106.21,130.115),0),'GPIO19':((105.35,128.8),0),'GPIO20':((102.115,126.64),6),'GPIO21':((103.731,125.067),0)}; by=collections.defaultdict(list)
for r in parts:
 for z in F[r].Pads():
  if z.GetNetname() in route_net:by[z.GetNetname()].append(pt(r,z.GetNumber()))
for n,(p,l) in extra.items():by[n].append((p,l,n,'retained escape'))
by['GPIO17'].append(pt('CN1',25));by['+3V3'].append(supply)
for z in F['J105'].Pads():
 if z.GetNetname().startswith('J105_'):by[z.GetNetname()].append(pt('J105',z.GetNumber()))
order=['/Audio/BTL_RAW_N','/Audio/MIC_SD','/Audio/RX_RESTORED','/Audio/MIC_MID','/Audio/MIC_WS','/Audio/MIC_BCLK','/Audio/MIC_2V5','/Audio/AUD_SELECT','GPIO17','J105_WS','J105_RX','J105_TX','J105_CLK','GPIO18','GPIO19','GPIO20','GPIO21','/Audio/BTL_RAW_P','/Audio/SPK_P','/Audio/SPK_N','+3V3']+sorted(n for n in by if n.startswith('/Audio/AUD') and n!='/Audio/AUD_SELECT');print('order',order,flush=True);assert set(order)==set(by)
for net in order:
 endpoints=by[net];width=.30 if net=='+3V3' or 'SPK_' in net else .20; done=[endpoints[0]];todo=endpoints[1:]
 while todo:
  _,i,j=min((math.dist(a[0],d[0]),i,j) for i,a in enumerate(done) for j,d in enumerate(todo));dst=todo.pop(j);connect(done[i],dst,width);done.append(dst)
 k.SaveBoard(str(W/'running.kicad_pcb'),b);json.dump(dict(routed=log,missing=miss),open(W/'route.json','w'),indent=1)
k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(A/'tidyboard.kicad_pcb'),b)
