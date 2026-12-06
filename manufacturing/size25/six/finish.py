"""Re-land unchanged legible legends and preserve the C901 in-barrel native stub.
DRC must independently check the result. Don't delete open copper or silence the rule.
"""
import sys,math,json
from pathlib import Path
import pcbnew as k
import shapely as s
from shapely import box,Polygon,STRtree
from shapely.affinity import translate
B=Path(sys.argv[1]);b=k.LoadBoard(str(B));src=k.LoadBoard('hardware/exact95/tidyboard.kicad_pcb');V=lambda x,y:k.VECTOR2I(round(x*1e6),round(y*1e6));xy=lambda p:tuple(v/1e6 for v in p);u=lambda t:t.m_Uuid.AsString(); mt=lambda b:{u(t):t for t in b.GetTracks()};old,new=mt(src),mt(b);uu='cc5c46cb-1c49-453b-a122-2860be4dc58d';vv='682958f8-271a-4c29-891e-f76faf1a6b76';ori=old[uu];v=old[vv].GetPosition();assert (ori.GetEnd()-v).EuclideanNorm()==0 and (ori.GetStart()-v).EuclideanNorm()<.3e6;via=new[vv].GetPosition();new[uu].SetStart(via+ori.GetStart()-v);new[uu].SetEnd(via)
F=k.F_SilkS;tar=['J102:1','J102 FAN','J610 SERVICE','J202 3S'];targets=[t for t in b.GetDrawings() if isinstance(t,k.PCB_TEXT) and any(t.GetText().startswith(s) for s in tar)];assert len(targets)==4

def bounds(o):
 q=o.GetBoundingBox();return box(*[v/1e6 for v in (q.GetLeft(),q.GetTop(),q.GetRight(),q.GetBottom())])
def poly(ps):
 out=[]
 for i in range(ps.OutlineCount()):
  ring=ps.COutline(i);xy0=[xy(ring.CPoint(j))for j in range(ring.PointCount())];
  if len(xy0)>=3:out.append(Polygon(xy0).buffer(0))
 return s.union_all(out)
occ=[]
for f in b.GetFootprints():
 if f.GetLayer()==k.F_Cu:
  g=poly(f.GetCourtyard(k.F_Cu));occ.append(g.buffer(.13) if not g.is_empty else f.GetBoundingHull() and poly(f.GetBoundingHull()).buffer(.13))
 for p in f.Pads():
  if p.IsOnLayer(k.F_Mask):occ.append(bounds(p).buffer(.24))
 for it in [*f.GraphicalItems(),f.Reference(),f.Value()]:
  if it.GetLayer()==F and (not hasattr(it,'IsVisible') or it.IsVisible()):occ.append(bounds(it).buffer(.16))
for t in b.GetDrawings():
 if t.GetLayer()==F and u(t) not in set(map(u,targets)):occ.append(bounds(t).buffer(.18))
ps=k.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(ps,False);inside=poly(ps).buffer(-.55);moves=[]
for t in sorted(targets,key=lambda t:-bounds(t).area):
 ox,oy=xy(t.GetPosition());alpha=t.GetTextAngle().AsDegrees();prefer=(ox,oy);best=None;tree=STRtree(occ)
 for ang in [alpha,alpha+90]:
  t.SetTextAngle(k.EDA_ANGLE(ang,k.DEGREES_T));g=bounds(t);q=g.bounds
  # Grid evaluation with STRtree; no shape approximation stronger than a bounding rectangle.
  for delta in sorted(((dx*.4,dy*.4) for dx in range(-58,59) for dy in range(-58,59)),key=lambda p:p[0]*p[0]+p[1]*p[1]):
   x,y=delta;score=math.hypot(x,y)+.3*(ang!=alpha)
   if best and score>=best[0]:break
   shifted=box(q[0]+x,q[1]+y,q[2]+x,q[3]+y)
   if inside.contains(shifted) and not tree.query(shifted,predicate='intersects').size:best=(score,ang,ox+x,oy+y,shifted);break
 assert best is not None, t.GetText();score,ang,x,y,g=best;t.SetTextAngle(k.EDA_ANGLE(ang,k.DEGREES_T));t.SetPosition(V(x,y));occ.append(g.buffer(.18));moves.append((t.GetText(),[ox,oy],[x,y],ang));print(moves[-1],flush=True)
(B.parent/'legends.json').write_text(json.dumps(moves,indent=2)+'\n');k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(B),b)
