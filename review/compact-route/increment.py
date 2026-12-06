"""Restore original H2-to-stitch vector at incremental board. The all-rule KiCad
DRC is weaker than the 0.45 mm manufacturing drill-wall rule. Carry every
adjacent copper endpoint, preserving existing layer, width and finished tool.
"""
import pcbnew as k,sys
from pathlib import Path
src,B=map(lambda s:Path(s).resolve(),sys.argv[1:]);s=k.LoadBoard(str(src));b=k.LoadBoard(str(B));uid='35eb43ac-4d2d-5f58-b433-e92d7e7e66bd';via=lambda b:next(t for t in b.GetTracks() if t.m_Uuid.AsString()==uid);hole=lambda b:b.FindFootprintByReference('H2').GetPosition();t=via(b);p=t.GetPosition();q=hole(b)+(via(s).GetPosition()-hole(s));print(p,q);assert (p-q).EuclideanNorm()<.45e6;q=p+k.VECTOR2I(round((q.x-p.x)*.35),round((q.y-p.y)*.35))
for t in b.GetTracks():
 if t.GetNetname()!='+5V':continue
 if t.GetStart()==p and t.GetEnd()==p:t.Move(q-p)
 else:
  if t.GetStart()==p:t.SetStart(q)
  if t.GetEnd()==p:t.SetEnd(q)
k.SaveBoard(str(B),b)
