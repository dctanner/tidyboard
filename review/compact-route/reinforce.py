"""Widen selected existing native conductors where foreign metal/access geometry
permits it, instead of assuming lower allowable current. Retain centerlines and
tools. Restrict growth near diff pairs, BMS Kelvin/switching paths and power-foils.
Native DRC/X2/thermal/reference screens remain independent.
"""
from pathlib import Path
import collections,math,json,sys,uuid
import pcbnew as k,shapely as s
B=Path(sys.argv[1]).resolve();b=k.LoadBoard(str(B));fixed={'+5V':1.0,'H1_VBUS':.6,'+PACK_PROTECTED':1.5,'S_PRE':.35,'+12V_SERVO':.55,'SERVO_12V_SW':.60,'/battery/SHUNT_LOW':1.2};L=[k.F_Cu,k.In2_Cu,k.In3_Cu,k.B_Cu];xy=lambda p:tuple(n/1e6 for n in p);ps=lambda o:[xy(o.CPoint(i))for i in range(o.PointCount())];
def poly(o):return s.union_all([s.Polygon(ps(o.COutline(i)),[ps(o.CHole(i,j))for j in range(o.HoleCount(i))]).buffer(0)for i in range(o.OutlineCount())]);
def geom(o,l):p=k.SHAPE_POLY_SET();o.TransformShapeToPolygon(p,l,0,2500,k.ERROR_OUTSIDE);return poly(p)
obs={l:[] for l in L};obnet={l:[] for l in L};tracks=list(b.GetTracks());cuts=k.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(cuts,False);board=poly(cuts).boundary;adds=[]
for l in L:
 for o in [*tracks,*b.GetPads()]:
  if not o.IsOnLayer(l):continue
  net=o.GetNetname();g=geom(o,l)
  if g.is_empty:continue
  if net.startswith(('HDMI','USB','PCI','CRX','CTX','G9_REF','G9_DELAY','S_ISP','S_ISN','/battery/BMS_SR')):g=g.buffer(.25)
  obs[l].append(g);obnet[l].append(net)
 for z in b.Zones():
  if not z.IsOnLayer(l):continue
  if z.GetIsRuleArea():g=poly(z.Outline());n='DO_NOT_ROUTE'
  elif z.GetNetname() not in ('GND',*fixed):g=poly(z.GetFilledPolysList(l));n=z.GetNetname()
  else:continue
  if not g.is_empty:obs[l].append(g);obnet[l].append(n)
 obs[l].append(board.buffer(.31));obnet[l].append('EDGE');
 # Narrowness can be at a pad neck rather than the full span. Only enlarge a
 # complete extant segment if its entire rounded cap fits the original spacing.
for net,dw in fixed.items():
 for l in L:
  tree=s.STRtree([g for g,n in zip(obs[l],obnet[l]) if n!=net]);
  for t in sorted(tracks,key=lambda o:o.m_Uuid.AsString()):
   if t.GetNetname()!=net or t.GetLayer()!=l or isinstance(t,(k.PCB_VIA,k.PCB_ARC)):continue
   a,c=xy(t.GetStart()),xy(t.GetEnd());g=s.LineString([a,c]);w=t.GetWidth()/1e6
   if g.length<.4:continue
   ij,ds=tree.query_nearest(g,return_distance=True);d=float(min(ds));new=math.floor(20*min(w+dw,2*(d-.255)))/20
   if new<=w+.0499:continue
   t.SetWidth(round(new*1e6));obs[l].append(g.buffer(new/2));obnet[l].append(net);adds.append((t.m_Uuid.AsString(),net,l,w,new,round(g.length,5)))
print('reinforced',len(adds),collections.Counter(x[1] for x in adds));k.SaveBoard(str(B),b);(B.parent/'reinforced.json').write_text(json.dumps(adds,indent=1)+'\n')
