"""Introduce a bounded 45-degree delay only where P reproaches its complementary trace and solid return. No extra transitions."""
import pcbnew as k,math,sys,json,uuid
from pathlib import Path
from shapely.geometry import LineString,Polygon
from shapely.ops import unary_union
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'hardware/tidyboard/tools'));from clearance import Index,pt
B=R/'hardware/compact-first-bay/tidyboard.kicad_pcb';b=k.LoadBoard(str(B));ix=Index(b);xy=lambda p:tuple(z/1e6 for z in p);n='USB30_D_P';cand=[];line=lambda t:LineString([xy(t.GetStart()),xy(t.GetEnd())]);h=1.15
for l,rl in [(k.F_Cu,k.In1_Cu),(k.B_Cu,k.In4_Cu)]:
 other=unary_union([line(t) for t in b.GetTracks() if t.GetNetname()=='USB30_D_N' and t.GetLayer()==l and not isinstance(t,k.PCB_VIA)]);gnds=[]
 for z in b.Zones():
  if z.GetNetname()!='GND' or not z.IsOnLayer(rl):continue
  ps=z.GetFilledPolysList(rl);ring=lambda p:[xy(p.CPoint(i)) for i in range(p.PointCount())]
  for j in range(ps.OutlineCount()):gnds.append(Polygon(ring(ps.COutline(j)),[ring(ps.CHole(j,q)) for q in range(ps.HoleCount(j))]).buffer(0))
 gnd=unary_union(gnds)
 for t in b.GetTracks():
  if isinstance(t,(k.PCB_VIA,k.PCB_ARC)) or t.GetLayer()!=l or t.GetNetname()!=n or t.GetLength()/1e6<3.1:continue
  a,c=xy(t.GetStart()),xy(t.GetEnd());L=math.dist(a,c);dx=(c[0]-a[0])/L;dy=(c[1]-a[1])/L;w=t.GetWidth()/1e6
  for side in [-1,1]:
   for j in range(1,int(4*(L-2*h-.4))):
    def q(d,e):return (round(a[0]+d*dx-e*dy*side,6),round(a[1]+d*dy+e*dx*side,6))
    qs=[q(j*.25,0),q(j*.25+h,h),q(j*.25+h+.4,h),q(j*.25+2*h+.4,0)];diff=LineString(qs);old=LineString([qs[0],qs[-1]])
    if not gnd.contains(diff.buffer(.25)) or diff.distance(other)<.3245 or not all(ix.clear((n,'USB30_D_N'),l,w,p,e,gap=.209) for p,e in zip(qs,qs[1:])):continue
    mean=lambda g:sum(g.interpolate(i/24,normalized=True).distance(other) for i in range(25))/25
    score=mean(diff)-mean(old);cand.append((score,t.m_Uuid.AsString(),t,[a]+qs+[c],l,w,mean(old),mean(diff)))
assert cand;score,_,t,qs,l,w,was,now=min(cand,key=lambda row:row[:2]);print('selected',t.m_Uuid.AsString(),qs,'mean P-N gap change',was,now,'added mm',2*(math.sqrt(2)-1)*h,flush=True)
g=t.GetParentGroup();
if g:g.RemoveItem(t)
b.Remove(t)
for i,(a,c) in enumerate(zip(qs,qs[1:])):
 e=k.PCB_TRACK(b);e.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'hybrid-bare-time/'+str(i)))));e.SetLayer(l);e.SetWidth(round(w*1e6));e.SetStart(pt(a));e.SetEnd(pt(c));e.SetNet(b.FindNet(n));b.Add(e)
 if g:g.AddItem(e)
k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(B),b)
