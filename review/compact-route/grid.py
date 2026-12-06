"""Keep precision of the original R2.5 profile. Translate its exact native arcs
on a 10 µm grid; the LP extremum needed <4 µm extra east/south land. Otherwise
KiCad's Gerber arc-centre rounding can leave tens-of-nm endpoint gaps.
"""
import pcbnew as k,sys
from pathlib import Path
S,B=map(lambda t:Path(t).resolve(),sys.argv[1:3]);src=k.LoadBoard(str(S));b=k.LoadBoard(str(B));from math import floor
D=tuple(map(float,sys.argv[3:5])) if len(sys.argv)>3 else (3.64,4.75);end=(188.6,198.7);V=lambda p:k.VECTOR2I(*p);u=lambda d:d.m_Uuid.AsString();orig={u(item):item for item in src.GetDrawings() if item.GetLayer()==k.Edge_Cuts}
for e in list(b.GetDrawings()):
 if e.GetLayer()!=k.Edge_Cuts:continue
 f=orig[u(e)];p,q=f.GetStart(),f.GetEnd();d=lambda p:V([round(D[i]*1e6) if p[i]/1e6>end[i]-3 else 0 for i in [0,1]]);dp,dq=d(p),d(q)
 if dp==dq:e.Move((p-dp)-e.GetStart())
 else:e.SetStart(p-dp);e.SetEnd(q-dq)
k.SaveBoard(str(B),b)
