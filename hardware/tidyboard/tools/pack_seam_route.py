"""Reseat the battery power trunks across the compact seam. Planar grid search,
then obstacle-checked straightening and native DRC. No new barrels, no change
to widths, no current credit for zone fill. Replaces only the named branches.
"""
import hashlib,heapq,math,uuid
import numpy as np
import pcbnew as k
import shapely as sh
from shapely.geometry import Polygon,LineString,box,Point

def route(b,delta,taps):
 ids=set();m=lambda x:k.FromMM(float(x));F,B,I=k.F_Cu,k.B_Cu,k.In2_Cu
 def cut(net,layer,pred):
  for t in list(b.GetTracks()):
   if not isinstance(t,k.PCB_VIA) and t.GetLayer()==layer and t.GetNetname()==net and pred(t): ids.add(t.m_Uuid.AsString());b.Remove(t);t.thisown=False
 # All routes end at real pads / existing width transitions or barrels.
 bat='/battery/';w=lambda t:t.GetWidth()/1e6
 cut('GND',F,lambda t:w(t)==6 and max(t.GetEndX(),t.GetStartX())>185.8e6)
 cut('GND',B,lambda t:w(t)==3 and t.m_Uuid.AsString()[:8] in {'08051919','7acc0770','ba71d05e','e242b14d'})
 cut(bat+'FUSED_POS',F,lambda t:t.m_Uuid.AsString()[:8] in {'bc05bb0a','ec89f8ef'})
 cut(bat+'RAW_POS',F,lambda t:w(t)==3)
 cut('GND',I,lambda t:max(t.GetStartX(),t.GetEndX())>210e6 and max(t.GetStartY(),t.GetEndY())<161e6)
 cut(bat+'TS_BMS',I,lambda t:True)
 cut(bat+'RAW_NEG',I,lambda t:min(t.GetStartY(),t.GetEndY())<161e6 and min(t.GetStartX(),t.GetEndX())<(240-delta)*1e6)
 bridges=[]
 if delta>=17:
  # Keep the output and four-terminal shunt on the tested 15-mm register;
  # retarget individual landing stubs instead of stretching them past FET pins.
  for t in list(b.GetTracks()):
   u=t.m_Uuid.AsString()[:8]
   if u=='421546a2' or (t.GetNetname()==bat+'SHUNT_LOW' and t.GetLayer()==F and abs(t.GetStartY()-t.GetEndY())>6e6) or (t.GetNetname() in [bat+'BMS_SRP',bat+'BMS_SRN'] and t.GetLength()>20e6):
    bridges.append((t.GetNetname(),t.GetLayer(),tuple(v/1e6 for v in t.GetStart()),tuple(v/1e6 for v in t.GetEnd()),w(t)));b.Remove(t);t.thisown=False
 if taps:
  for i in range(4):
   for l in (F,B,I):cut(bat+f'TAP{i}',l,lambda t:True)
 def path(net,l,a,e,width,gap=.4,step=.35):
  # Only search the battery bay; exact pad shapes + stroked tracks, bores,
  # all foreign nets. Region never overlaps CM5, RF, rule areas, or connectors off-board.
  frame=box(180,130+width/2+.55,(256 if taps else 263)-delta-width/2-.55,207.35-width/2-.55);obs=[]
  if taps:frame=frame.union(box(208.5+width/2+.55,125.4+width/2+.55,256-delta-width/2-.55,132))
  for t in [*b.GetTracks(),*(p for f in b.GetFootprints() for p in f.Pads())]:
   if not t.IsOnLayer(l) or t.GetNetname()==net:continue
   r=t.GetBoundingBox();
   if r.GetRight()<174e6 or r.GetBottom()<128e6: continue
   poly=k.SHAPE_POLY_SET();t.TransformShapeToPolygon(poly,l,0,2000,k.ERROR_OUTSIDE)
   for i in range(poly.OutlineCount()):
    pts=[(v.x/1e6,v.y/1e6) for v in poly.COutline(i).CPoints()]
    if len(pts)>2:obs.append(Polygon(pts).buffer(width/2+gap,quad_segs=10))
  legal=frame.difference(sh.union_all(obs));sh.prepare(legal)
  for pt in (a,e): assert legal.covers(Point(pt)),('no terminal clearance',net,l,pt)
  def clear(a,b):return legal.covers(LineString((a,b)))
  if clear(a,e):res=[a,e]
  else:
   # raster used only to propose chords; every accepted segment is then checked.
   X=np.arange(180,263-delta,step);Y=np.arange(125,207.35,step);xx,yy=np.meshgrid(X,Y);ok=sh.contains_xy(legal,xx,yy);xy=lambda n:(X[n[0]],Y[n[1]])
   def near(a):
    i,j=round((a[0]-180)/step),round((a[1]-125)/step);choices=[]
    for n in ((i+u,j+v) for u in range(-4,5) for v in range(-4,5)):
     if 0<=n[0]<len(X) and 0<=n[1]<len(Y) and ok[n[1],n[0]] and clear(a,xy(n)):choices.append((math.dist(a,xy(n)),n))
    assert choices,('no grid access',net,a);return min(choices)[1]
   s,g=near(a),near(e);q=[(math.dist(s,g),0,s)];h={s:0};pre={}
   while q:
    _,dist,n=heapq.heappop(q)
    if n==g:break
    if dist>h[n]:continue
    for u,v in [(-1,0),(1,0),(0,1),(0,-1),(-1,-1),(-1,1),(1,-1),(1,1)]:
     nn=n[0]+u,n[1]+v
     if not (0<=nn[0]<len(X) and 0<=nn[1]<len(Y) and ok[nn[1],nn[0]]): continue
     nd=dist+math.hypot(u,v)
     if nd<h.get(nn,1e12) and clear(xy(n),xy(nn)):pre[nn]=n;h[nn]=nd;heapq.heappush(q,(nd+math.dist(nn,g),nd,nn))
   else:raise ValueError(('no route',net,l,a,e))
   pts=[e,xy(g)]
   while g!=s:g=pre[g];pts.append(xy(g))
   pts.append(a);pts.reverse();res=[a];i=0
   while i<len(pts)-1:
    j=len(pts)-1
    while j>i and not clear(res[-1],pts[j]):j-=1
    assert j>i;res.append(pts[j]);i=j
  for j,(v,u) in enumerate(zip(res,res[1:])):
   if math.dist(v,u)<1e-6:continue
   t=k.PCB_TRACK(b);t.SetStart(k.VECTOR2I(*(m(i) for i in v)));t.SetEnd(k.VECTOR2I(*(m(i) for i in u)));t.SetWidth(m(width));t.SetLayer(l);t.SetNet(b.FindNet(net));t.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,f'tidyboard:pack:seam:{net}:{l}:{a}:{e}:{j}'))));b.Add(t)
  print(net,l,round(sum(math.dist(i,j) for i,j in zip(res,res[1:])),3),len(res)-1,'segments',flush=True)
 lift=min(7,max(0,delta-6));outdelta=min(15,delta) if delta>=17 else delta;
 for n,l,a,e,wid in [(bat+'FUSED_POS',B,(203.5,184),(217.08-outdelta,187.6+lift),2.8),(bat+'RAW_POS',F,(235.8-outdelta,191),(227-outdelta,187.6+lift),3),('GND',F,(242-delta,167),(185.75,196.25),6),('GND',B,(232-delta,166),(184.08,197),3)]:path(n,l,a,e,wid)
 for n,l,a,e,wid in bridges:path(n,l,a,e,wid,.21,.18)
 probe=4.4 if delta>=17 else 5
 for n,a,e in [('GND',(232-probe,138),(235.175-delta,158)),(bat+'RAW_NEG',(228-probe,138),(235.175-delta,155)),(bat+'TS_BMS',(230-probe,138),(233.175-delta,153))]:
  for l in (k.In4_Cu,k.In3_Cu,I,B):
   try:path(n,l,a,e,.2,.23);break
   except (AssertionError,ValueError):pass
  else:raise ValueError(('no signal path',n))
 if taps:
  for i in [1,0,2,3]:
   a=(250-delta-2.5*i,130);e=(254.4625-delta,147+2.5*i)
   for l in ([F] if i==1 else [I,k.In3_Cu,k.In4_Cu,B,F]):
    try:path(bat+f'TAP{i}',l,a,e,.2,.23);break
    except (ValueError,AssertionError):pass
   else:raise ValueError(('no tap path',i))
