#!/usr/bin/env python3
"""One-port native six-layer ECO. Minimise displacement propagated from the mouth.
Use swept-feature separating axes, not net-list packing. Preserves widths, arcs,
via tools, FP geometry, CM5 fit; no assumption that a solved move passes DRC/CAM.
Run at repo root, under KiCad 10 + Shapely 2/scipy (see README). Output is a scratch project.
"""
import argparse, collections, heapq, json, math, shutil
from pathlib import Path
import pcbnew as k
import numpy as np
from scipy.spatial import cKDTree
from shapely import Point, LineString, Polygon, STRtree, box, shortest_line

P=argparse.ArgumentParser();P.add_argument('mm',type=float);P.add_argument('dest',type=Path);P.add_argument('--source',type=Path,default=Path('hardware/exact95'));P.add_argument('--edge',choices=['east','south','west'],default='east');P.add_argument('--core',type=float,default=150.);P.add_argument('--under-fuse',action='store_true');P.add_argument('--paired',action='store_true');a=P.parse_args();D=a.mm; W=a.dest
assert 0<D<15 and not W.exists();shutil.copytree(a.source,W);B=W/'tidyboard.kicad_pcb';b=k.LoadBoard(str(B)); assert b.GetCopperLayerCount()==6
layers=set(b.GetEnabledLayers().CuStack()); lim=a.core; prec=1e6
def rotateframe(undo=False):
 # Exact quarter-turn about origin and translation; solve both axes in one canonical frame.
 O=k.VECTOR2I(0,0); V=k.VECTOR2I(-10000000,285000000) if a.edge=='south' else k.VECTOR2I(285000000,300000000); ang=90 if a.edge=='south' else 180; A=k.EDA_ANGLE(-ang if undo else ang,k.DEGREES_T)
 for ob in [*b.GetFootprints(),*b.GetTracks(),*b.Zones(),*b.GetDrawings()]:
  if undo:ob.Move(-V);ob.Rotate(O,A)
  else:ob.Rotate(O,A);ob.Move(V)
if a.under_fuse:
 f=b.FindFootprintByReference('F201'); pp=list(f.Pads());old=sorted((p.GetNumber(),tuple(p.GetPosition())) for p in pp);xx=[p.GetPosition().x for p in pp];mid=k.VECTOR2I((min(xx)+max(xx))//2,0);f.Flip(mid,k.FLIP_DIRECTION_LEFT_RIGHT);assert old==sorted((p.GetNumber(),tuple(p.GetPosition())) for p in f.Pads()),'asymmetric fuse lands'
if a.edge!='east':rotateframe()
xy=lambda v:(v.x/prec,v.y/prec)
def vec(x,y):return k.VECTOR2I(round(x*prec),round(y*prec))
def rings(p):
 for i in range(p.OutlineCount()):
  o=p.COutline(i); yield [xy(o.CPoint(j)) for j in range(o.PointCount())]

def bounds(f):
 z=f.GetBoundingBox(False,False); return [n/prec for n in [z.GetLeft(),z.GetTop(),z.GetRight(),z.GetBottom()]]
# Graph arc (driver -> follower, allowed relative horizontal approach mm).
nodes={};loc=[];graph=[];start={};nodeName=[]
def node(key,pos):
 if key not in nodes:
  nodes[key]=len(loc);loc.append(pos);graph.append({});nodeName.append(str(key))
 return nodes[key]
def edge(i,j,w):
 if i!=j and w<=D+1e-5 and w<graph[i].get(j,1e5):graph[i][j]=max(0,w)
def eq(i,j):edge(i,j,0);edge(j,i,0)
def seed(i,v):start[i]=max(start.get(i,0),min(D,v))
# Keys for coincident track/via termini; vias implicitly link all layers.
def pt(p):return node(tuple(p),xy(p))
# Each shape = expansion of base point/line/convex hull by radius. Store an independent
# displacement variable per line endpoint, otherwise one rigid variable.
items=[]; objs=[];fns={};tns={};locations=[];segments={};hdstations=[]
def add(shape,vs,r,n,l,kind):
 if shape.is_empty or shape.bounds[2]<lim-8:return
 items.append((shape,vs,r,n,set(l),kind));objs.append(shape.buffer(r) if r>0 else shape)
F={f.GetReference():f for f in b.GetFootprints()};uids=lambda o:o.m_Uuid.AsString();rigid=[]
for ref,f in F.items():
 l,t,h,bot=bounds(f);i=node(('part',ref),xy(f.GetPosition()));fns[ref]=i
 # East mouth and launch group stays a rigid SI/power cell, not a shortened connector.
 if a.edge=='east' and ref=='J530':rigid.append(i)
 if h>190-D-.2 and ref!='J530':seed(i,h-(190-D-.2))
 for layer,side in [(k.F_CrtYd,60),(k.B_CrtYd,61)]:
  for ring in rings(f.GetCourtyard(layer)):
   poly=Polygon(ring).convex_hull; add(poly,[i],0,ref,[side],'court')
 for p in f.Pads():
  ps=set(p.GetLayerSet().CuStack())&layers
  if not ps:continue
  for ring in rings(p.GetEffectivePolygon(next(iter(ps)))):
   poly=Polygon(ring).convex_hull;add(poly,[i],0,p.GetNetname(),ps,'pad')
for t in b.GetTracks():
 p,q=t.GetStart(),t.GetEnd();i,j=pt(p),pt(q);ids=[i,j];ls=layers if isinstance(t,k.PCB_VIA) else [t.GetLayer()];net=t.GetNetname(); r=(t.GetWidth(k.F_Cu) if isinstance(t,k.PCB_VIA) else t.GetWidth())/2/prec
 if isinstance(t,k.PCB_VIA):
  add(Point(xy(p)),[i],r,net,ls,'via');add(Point(xy(p)),[i],t.GetDrillValue()/2/prec,uids(t),[77],'hole')
 elif isinstance(t,k.PCB_ARC):
  eq(i,j);pp=k.SHAPE_POLY_SET();t.TransformShapeToPolygon(pp,t.GetLayer(),0,3000,k.ERROR_OUTSIDE)
  for ring in rings(pp):add(Polygon(ring).convex_hull,[i],0,net,ls,'arc')
 else:
  # Resolve long run/tee constraints at local waypoints rather than equating an
  # entire 40 mm trunk to a single pad that overlaps one point on it.
  n=max(1,math.ceil(math.dist(xy(p),xy(q))/1.5)) if max(p.x,q.x)/prec>lim-5 else 1
  pts=[k.VECTOR2I(round(p.x+(q.x-p.x)*s/n),round(p.y+(q.y-p.y)*s/n)) for s in range(n+1)]
  ids=list(map(pt,pts));segments[uids(t)]=pts
  for v,w in zip(ids,ids[1:]):add(LineString([loc[v],loc[w]]),[v,w],r,net,ls,'seg')
 tns[uids(t)]=ids
 for u in ids:
  x,y=loc[u]
  if a.paired and net.startswith(('HDMI0_TX','HDMI0_CLK')) and net.endswith(('_P','_N')):
   # Constrain every pair's P/N to common movement along the bundle, including
   # intermediate route stations, to avoid independent-length ballooning.
   station=x+10 if a.edge=='south' else 300-y if a.edge=='west' else y
   if station>144 and t.GetLayer()==k.B_Cu:hdstations.append((net[:-2],station,u))
  if x>190-D-r-.55:seed(u,x+r+.55-(190-D))
  if a.edge=='east' and net.startswith('USB30_D_') and x>181 and y<122:rigid.append(u)
stations=sorted(set(hdstations));
for (si,ai,i),(sj,aj,j) in zip(stations,stations[1:]):
 if si==sj:edge(i,j,.16*(aj-ai));edge(j,i,.16*(aj-ai))
for i in rigid:eq(i,fns['J530'])
for r in ({'east':['J530'],'south':['J201','HDMI1','SW3'],'west':['J610']}[a.edge]):seed(fns[r],D)
# Keep rigid aligned two-rail paths adjacent to mouth when possible. No layer change.
tree=STRtree(objs);print('features',len(items),flush=True)
for A,(ga,va,ra,na,la,ka) in enumerate(items):
 if ga.bounds[2]<lim-1:continue
 for BB in tree.query(objs[A],predicate='dwithin',distance=D+.45):
  C=int(BB)
  if C<=A:continue
  gb,vb,rb,nb,lb,kb=items[C]
  if not la.intersection(lb) or (len(va)==len(vb)==1 and va==vb):continue
  sl=shortest_line(ga,gb);dist=sl.length;gap=dist-ra-rb
  if na==nb and ka!='court':
   if gap>.008:continue
   if ka in ('seg','arc') and kb in ('seg','arc'):
    if na not in ('P0_VBUS','+PACK_PROTECTED') or ka!='seg' or kb!='seg':continue
    # Bind non-coincident P0 tail tees, but not entire parallel mesh runs.
    if set(va)&set(vb):continue
    if not any(Point(loc[i]).distance(gb)<.02 for i in va) and not any(Point(loc[j]).distance(ga)<.02 for j in vb):continue
   # Pin, barrel and snapped route junctions: preserve relative offsets for the
   # touching endpoint(s). Internal tee/tapped crossing stays rigid.
   def touches(g,ids,other,rad):
    if len(ids)==1:return ids
    n=[i for i in ids if Point(loc[i]).distance(other)<=rad+.009];return n or ids
   aa=touches(ga,va,gb,ra+rb);bb=touches(gb,vb,ga,ra+rb)
   if set(aa)&set(bb):continue
   for i in aa:
    for j in bb:eq(i,j)
   continue
  if dist<=1e-8:
   for i in va:
    for j in vb:eq(i,j)
   continue
  (x,y),(xx,yy)=list(sl.coords);nx=(xx-x)/dist;ny=(yy-y)/dist
  if abs(nx)<1e-7:continue
  # Source already has tightly scoped rules: retain any already-tighter separation.
  # Extra .03 handles polygon approximation + rotated track capsule corners.
  clear=min(gap,.28 if ka!='court' else .16)
  def support(g,ids,nx,ny,base):
   if len(ids)==1:return [(ids[0],base)]
   return [(i,loc[i][0]*nx+loc[i][1]*ny) for i in ids]
  sa=support(ga,va,nx,ny,x*nx+y*ny);sb=support(gb,vb,nx,ny,xx*nx+yy*ny)
  for i,ui in sa:
   for j,uj in sb:
    slack=max(0,(uj-ui-ra-rb-clear)/abs(nx))
    if nx>0:edge(j,i,slack)
    else:edge(i,j,slack)
delta=np.zeros(len(loc));heap=[];parent={}
for i,v in start.items():
 if v>0:delta[i]=v;heapq.heappush(heap,(-v,i))
while heap:
 v,i=heapq.heappop(heap);v=-v
 if v<delta[i]:continue
 for j,w in graph[i].items():
  z=v-w
  if z>delta[j]+1e-9:delta[j]=z;parent[j]=i;heapq.heappush(heap,(-z,j))
cold=max((d for d,(x,y) in zip(delta,loc) if x<lim),default=0.); print('mx displacement frozen area',cold,flush=True)
for i in sorted((i for i,(x,y) in enumerate(loc) if x<lim),key=lambda i:-delta[i])[:2]:
 if delta[i]>0:
  path=[i]
  while path[-1] in parent:path.append(parent[path[-1]])
  print('bound witness',[(nodeName[j],round(delta[j],3)) for j in path],flush=True)
assert cold<1e-6,'infeasible: motion crosses fixed left core'
# Rounding to 1 um makes rigid transforms exactly common while retaining sub-um old coordinates.
print('CM5 body & mates shifts', [(r,delta[fns[r]]) for r in ('MODULE1','CN1','CN2')],flush=True)
assert max(delta[fns[r]] for r in ('MODULE1','CN1','CN2'))<.0000001, 'fixed CM5 mate pair would move'
delta=np.round(delta,3); disp={r:float(delta[i]) for r,i in fns.items() if delta[i]};print('part motion',disp,flush=True)
def shift(p,dx):return p-k.VECTOR2I(round(prec*dx),0)
for r,f in F.items():
 if r in disp:f.Move(vec(-disp[r],0))
for t in list(b.GetTracks()):
 ds=delta[tns[uids(t)]]
 if len(set(ds))==1:
  if ds[0]:t.Move(vec(-ds[0],0))
 else:
  pts=[shift(p,d) for p,d in zip(segments[uids(t)],ds)]; simp=[pts[0]]
  for j in range(1,len(pts)-1):
   u,v,w=pts[j-1:j+2]
   if abs((v.x-u.x)*(w.y-v.y)-(v.y-u.y)*(w.x-v.x))>5e6:simp.append(v)
  simp.append(pts[-1]);g=t.GetParentGroup()
  for m,(p,q) in enumerate(zip(simp,simp[1:])):
   item=t if m==0 else t.Duplicate();item.SetStart(p);item.SetEnd(q)
   if m:b.Add(item);g.AddItem(item) if g else None
# Region vertices carried by nearest actual copper/part anchor; broad plane borders
# keep their original inset from the new extreme, unchanged opposite edge.
near=cKDTree(loc)
for z in b.Zones():
 o=z.Outline();z.UnFill();bb=o.BBox();broad=bb.GetWidth()>80*prec
 for j in range(o.FullPointCount()):
  p=o.CVertex(j);x,y=xy(p); ds,ix=near.query([x,y],k=4); weights=1/np.maximum(.00001,ds)**2;d=float(sum(delta[ix]*weights)/sum(weights))
  if broad and x>189.5:d=D
  if x<lim:d=0
  if d:o.SetVertex(j,shift(p,d))
for e in b.GetDrawings():
 if e.GetLayer()==k.Edge_Cuts:
  p,q=e.GetStart(),e.GetEnd();x,y=xy(p);xx,yy=xy(q)
  if min(x,xx)>185:e.Move(vec(-D,0))
  elif x>185:e.SetStart(shift(p,D))
  elif xx>185:e.SetEnd(shift(q,D))
 else:
  x,y=xy(e.GetPosition());ds,i=near.query([x,y]);d=delta[i];
  if a.edge=='south' and isinstance(e,k.PCB_TEXT):
   if 'J202' in e.GetText():d=delta[fns['J202']]
   if 'J102' in e.GetText():d=D
  if d:e.Move(vec(-d,0))
if a.edge!='east':rotateframe(True)
print('fill',flush=True);k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(B),b);print('saved',B,flush=True)
(W/'moves.json').write_text(json.dumps(dict(edge=a.edge,trim_mm=D,part_motion_inward_mm=disp,rigid_launch_refs=['J530'] if a.edge=='east' else ['J201','HDMI1'],shifted_nodes=sum(int(v>0) for v in delta)),indent=2)+'\n')
