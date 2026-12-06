#!/usr/bin/env python3
"""Retain pads, copper widths, tools and nets. Translate rigid cells and propagate
edge-directed demands into the native routing graph. Native DRC is mandatory:
constraints on projected obstacles are a search heuristic, not sign-off.
Usage: KiCad 10 python route.py SOURCE_PROJECT DEST_PROJECT DX DY --cache FILE
"""
import argparse, collections, hashlib, heapq, json, math, pickle, shutil, uuid
from pathlib import Path
import numpy as np, pcbnew as k, shapely as s
from scipy.spatial import cKDTree
P=argparse.ArgumentParser();P.add_argument('source',type=Path);P.add_argument('dest',type=Path);P.add_argument('dx',type=float);P.add_argument('dy',type=float);P.add_argument('--cache',type=Path,required=True);P.add_argument('--flip',default='Q201');P.add_argument('--no-seed',action='store_true');P.add_argument('--lp',action='store_true');a=P.parse_args()
b=k.LoadBoard(str(a.source/'tidyboard.kicad_pcb'));F={f.GetReference():f for f in b.GetFootprints()};tracks=list(b.GetTracks()); uid=lambda t:t.m_Uuid.AsString();tracks.sort(key=uid); xy=lambda p:np.array(list(p))/1e6; V=lambda x:k.VECTOR2I(*map(int,x));vxy=lambda t:V(np.rint(np.array(t)*1e6));
for r in filter(None,a.flip.split(',')):
 f=F[r]; prev={p.GetNumber():tuple(p.GetPosition()) for p in f.Pads()};f.Flip(f.GetPosition(),k.FLIP_DIRECTION_TOP_BOTTOM);assert prev=={p.GetNumber():tuple(p.GetPosition()) for p in f.Pads()};assert f.IsFlipped()
source=hashlib.sha256((a.source/'tidyboard.kicad_pcb').read_bytes()).hexdigest();key=(source,a.flip,hashlib.sha256(Path(__file__).read_bytes()).hexdigest());
def build():
 keys={};loc=[];fn={};tt={};geom=[];nets=[];rad=[];names=[];ls=[];vs=[];fds=[]; rigid=[];lim=[141,141];layers=set(b.GetEnabledLayers().CuStack());
 def node(key,pt):
  if key not in keys:keys[key]=len(loc);loc.append(list(pt))
  return keys[key]
 def pt(p):return node(tuple(p),xy(p))
 def eq(i,j):
  if i!=j:rigid.append((i,j))
 def shape(g,n,r,layer,vs_,name):
  if g.bounds[2]<lim[0]-3 and g.bounds[3]<lim[1]-3:return
  geom.append(g);nets.append(n);rad.append(r);ls.append(layer);vs.append(vs_);names.append(name)
 def rings(p):
  for i in range(p.OutlineCount()):
   o=p.COutline(i);yield s.Polygon([xy(o.CPoint(j)) for j in range(o.PointCount())]).convex_hull
 for r,f in sorted(F.items()):
  i=node(r,xy(f.GetPosition()));fn[r]=i
  for l in ([] if r=='MODULE1' else [k.F_CrtYd,k.B_CrtYd]):
   for g in rings(f.GetCourtyard(l)):shape(g,r,0,[l],[i],'court')
  for p in f.Pads():
   layer=set(p.GetLayerSet().CuStack())&layers
   if layer:
    for g in rings(p.GetEffectivePolygon(next(iter(layer)))):shape(g,p.GetNetname(),0,layer,[i],'pad')
   if p.GetDrillSize().x:
    shape(s.Point(xy(p.GetPosition())),uid(p),max(p.GetDrillSize())/2e6,[90],[i],'hole')
 for t in tracks:
  p,q=t.GetStart(),t.GetEnd();i,j=pt(p),pt(q);ids=[i,j];net=t.GetNetname();l=t.GetLayer();radius=t.GetWidth(k.F_Cu)/2e6 if isinstance(t,k.PCB_VIA) else t.GetWidth()/2e6
  if isinstance(t,k.PCB_VIA):shape(s.Point(xy(p)),net,radius,layers,[i],'via');shape(s.Point(xy(p)),uid(t),t.GetDrillValue()/2e6,[90],[i],'hole')
  elif isinstance(t,k.PCB_ARC):
   eq(i,j);o=k.SHAPE_POLY_SET();t.TransformShapeToPolygon(o,l,0,3000,k.ERROR_OUTSIDE)
   for g in rings(o):shape(g,net,0,[l],[i],'arc')
  else:
   n=max(1,math.ceil(np.linalg.norm(xy(p)-xy(q))/2.0)) if max(p.x,q.x)>137e6 or max(p.y,q.y)>137e6 else 1
   ids=[pt(V([(p.x*(n-v)+q.x*v+n//2)//n,(p.y*(n-v)+q.y*v+n//2)//n])) for v in range(n+1)]
   for i,j in zip(ids,ids[1:]):
    if i!=j:shape(s.LineString([loc[i],loc[j]]),net,radius,[l],[i,j],'seg')
  tt[uid(t)]=ids
 print('features',len(geom),'vertices',len(loc),flush=True);garr=np.array(geom,dtype=object);rarr=np.array(rad);pairs=[];
 for l in sorted(set.union(*[set(x) for x in ls])):
  ix=np.array([i for i,mask in enumerate(ls) if l in mask]);surf=np.array([g.buffer(float(r),quad_segs=6) if r else g for g,r in zip(garr[ix],rarr[ix])],dtype=object);tree=s.STRtree(surf);ii,jj=tree.query(surf,predicate='dwithin',distance=3.7);take=ii<jj;pairs.append(np.column_stack([ix[ii[take]],ix[jj[take]]]))
 pairs=np.unique(np.vstack(pairs),axis=0);print('neighbors',len(pairs),flush=True);ar=pairs[:,0];br=pairs[:,1];sl=s.shortest_line(garr[ar],garr[br]);dist=s.length(sl);starts=s.get_point(sl,0);ends=s.get_point(sl,-1);sx=s.get_x(starts);sy=s.get_y(starts);ex=s.get_x(ends);ey=s.get_y(ends);G=[collections.defaultdict(dict),collections.defaultdict(dict)];constraints=[];
 def edge(ax,i,j,w):
  if i!=j and w<10 and w<G[ax][i].get(j,1e6):G[ax][i][j]=max(0,float(w))
 for a0,(A,B) in enumerate(pairs):
  va,vb=vs[A],vs[B];ka,kb=names[A],names[B];d=dist[a0];gap=d-rad[A]-rad[B];
  if va==vb:continue
  if nets[A]==nets[B] and ka!='court':
   if gap>.006 or (ka==kb=='seg' and set(va)&set(vb)):continue
   if ka==kb=='seg':
    # Width overlap along an unbroken wide trunk is not a tee. Lock only an
    # actual endpoint on the other centerline; never zipper both margins.
    if not any(s.Point(loc[i]).distance(geom[B])<.004 for i in va) and not any(s.Point(loc[j]).distance(geom[A])<.004 for j in vb):continue
   def touching(ix,other):
    if len(vs[ix])==1:return vs[ix]
    touched=[v for v in vs[ix] if s.Point(loc[v]).distance(geom[other])<(max(rad[other],.012)+.07 if names[other] in ('pad','via') else .012)];return touched
   va1,vb1=touching(A,B),touching(B,A)
   if not set(va1)&set(vb1):
    for i in va1:
     for j in vb1:eq(i,j)
   continue
  if d<=1e-8:
   for i in va:
    for j in vb:eq(i,j)
   continue
  nx,ny=(ex[a0]-sx[a0])/d,(ey[a0]-sy[a0])/d
  if not math.isfinite(nx):continue
  clear=min(gap,.262 if ka=='hole' else .225 if ka!='court' else .065);rr=rad[A]+rad[B]+clear
  for i in va:
   ui=(sx[a0]*nx+sy[a0]*ny) if len(va)==1 else loc[i][0]*nx+loc[i][1]*ny
   for j in vb:
    uj=(ex[a0]*nx+ey[a0]*ny) if len(vb)==1 else loc[j][0]*nx+loc[j][1]*ny
    if i!=j:constraints.append((i,j,nx,ny,max(0.,uj-ui-rr)))
    for ax,n in enumerate((nx,ny)):
     if abs(n)>.002:edge(ax,j if n>0 else i,i if n>0 else j,(uj-ui-rr)/abs(n))
 for grp in [('MODULE1','CN1','CN2'),('K301','R301','D301'),('Q201','Q202','R201','R215','R216','R202','R203','R205')]:
  for r in grp[1:]:eq(fn[grp[0]],fn[r])
 for i,j in set(rigid):
  for ax in (0,1):edge(ax,i,j,0);edge(ax,j,i,0)
 return np.array(loc),fn,tt,G,constraints,list(set(rigid))
if a.cache.exists():
 ck,data=pickle.loads(a.cache.read_bytes());assert ck==key,'incompatible cache'
else:
 data=build();a.cache.write_bytes(pickle.dumps((key,data)))
loc,fn,tt,G,cons,rigid=data;delta=np.zeros_like(loc);end=np.array([188.6,198.7]);D=np.array([a.dx,a.dy]);
for ax in ([] if a.lp else [0,1]):
 dd=D[ax];start={};
 def seed(i,x):start[i]=max(start.get(i,0),max(0,min(dd,x)))
 for i,p in enumerate(loc):seed(i,p[ax]-(end[ax]-dd-.95))
 for r,f in F.items():
  bb=f.GetBoundingBox(False,False);seed(fn[r],xy(bb.GetEnd())[ax]-(end[ax]-dd-.12))
 for r in (['J530'] if ax==0 else ['J201','HDMI1','SW3','J102','H1']):seed(fn[r],dd)
 if not a.no_seed:
  for r,factor in ({'Q201':1,'J201':1,'K301':.65,'Q301':.5,'J301':.55,'Q900':.47,'H3':1} if ax==0 else {'Q201':.28,'K301':.64,'Q301':.50,'J301':.55,'Q900':.35,'U201':.80,'J202':.8,'J203':.80,'J401':.55}).items():seed(fn[r],dd*factor)
 # Honor fixed west/north boundaries and the assembled CM5 core. Shortest reverse
 # distance is the maximum feasible approach to any immobile anchor.
 rev=collections.defaultdict(list)
 for i,nbs in G[ax].items():
  for j,w in nbs.items():rev[j].append((i,w))
 frozen=[i for i,p in enumerate(loc) if p[ax]<([139,140][ax])];frozen+= [fn[r] for r in ('MODULE1','CN1','CN2')];caps=np.zeros(len(loc))+dd;heap=[(0.,i) for i in frozen];caps[frozen]=0;heapq.heapify(heap)
 while heap:
  w,i=heapq.heappop(heap)
  if w>caps[i]:continue
  for j,weight in rev[i]:
   c=w+weight
   if c<caps[j]-1e-9:caps[j]=c;heapq.heappush(heap,(c,j))
 print('edge travel capacity',ax,[(r,round(caps[fn[r]],2)) for r in ('J530','J201','K301','HDMI1','Q201')],flush=True)
 start={i:min(w,caps[i]) for i,w in start.items()};heap=[(-w,i) for i,w in start.items() if w>0];heapq.heapify(heap);v=delta[:,ax];
 for i,w in start.items():v[i]=w
 while heap:
  neg,i=heapq.heappop(heap);w=-neg
  if w<v[i]:continue
  for j,allow in G[ax].get(i,{}).items():
   y=w-allow
   if y>v[j]+1e-9:v[j]=y;heapq.heappush(heap,(-y,j))
if a.lp:
 from coupled import solve
 delta,D=solve(loc,fn,tt,cons,rigid,D,F,tracks)
delta=np.round(delta,5);print('moved',[(r,delta[fn[r]].tolist()) for r in ('CN1','K301','R301','Q201','J201','Q900','HDMI1','J530','J610','J611')],flush=True)
assert not a.dest.exists();shutil.copytree(a.source,a.dest);bfile=a.dest/'tidyboard.kicad_pcb';
for r,f in F.items():
 d=delta[fn[r]]
 if any(d):f.Move(-vxy(d))
for t in tracks:
 ids=tt[uid(t)];ds=delta[ids];d=ds[0]
 if np.all(ds==d):
  if any(d):t.Move(-vxy(d))
 else:
  pts=[vxy(loc[i]-delta[i]) for i in ids]; simp=[pts[0]]
  for j in range(1,len(pts)-1):
   u,v,w=pts[j-1:j+2]
   if abs((v.x-u.x)*(w.y-v.y)-(v.y-u.y)*(w.x-v.x))>5e6:simp.append(v)
  simp.append(pts[-1]);g=t.GetParentGroup();srcid=uid(t)
  for i,(p,q) in enumerate(zip(simp,simp[1:])):
   if p==q:continue
   o=t if i==0 else t.Duplicate();o.SetStart(p);o.SetEnd(q)
   if i:o.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,f'compact-first/{srcid}/{i}'))));b.Add(o);g.AddItem(o) if g else None
near=cKDTree(loc)
def interp(p):
 d,i=near.query(p,k=4);weights=1/np.maximum(d,1e-5)**2;return np.average(delta[i],axis=0,weights=weights)
for z in b.Zones():
 o=z.Outline();z.UnFill();bb=o.BBox();broad=[bb.GetWidth()>75e6,bb.GetHeight()>80e6]
 for j in range(o.FullPointCount()):
  p=o.CVertex(j);pos=xy(p);d=interp(pos)
  for ax in [0,1]:
   if broad[ax] and pos[ax]>end[ax]-.7:d[ax]=D[ax]
  if any(d):o.SetVertex(j,p-vxy(d))
for e in b.GetDrawings():
 if e.GetLayer()==k.Edge_Cuts:
  p,q=e.GetStart(),e.GetEnd();d=lambda v:vxy((xy(v)>end-3)*D);dp,dq=d(p),d(q)
  if dp==dq:e.Move(-dp)
  else:e.SetStart(p-dp);e.SetEnd(q-dq)
 else:
  _,i=near.query(xy(e.GetPosition()));d=delta[i].copy()
  if isinstance(e,k.PCB_TEXT):
   for r in F:
    if e.GetText().startswith(r+':') or e.GetText().startswith(r+' '):d=delta[fn[r]].copy();break
   if 'SW900 ARM' in e.GetText():d[1]=D[1]
  e.Move(-vxy(d))
print('fill',flush=True);k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(bfile),b);res=hashlib.sha256(bfile.read_bytes()).hexdigest();(a.dest/'compact-moves.json').write_text(json.dumps(dict(source=source,board=res,trim_east_south_mm=D.tolist(),turned_under=a.flip.split(','),translated_west_north_mm={r:delta[i].tolist() for r,i in sorted(fn.items()) if any(delta[i])}),indent=2)+'\n');print(res,flush=True)
