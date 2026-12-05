"""Native post-process on d2847e3 joined board. Work on an independent checkout.
Only low-cost interfaces are stretched; device pad groups keep their geometry.
"""
import argparse,hashlib
from pathlib import Path
import pcbnew as k

def vec(x,y):return k.VECTOR2I(round(x*1e6),round(y*1e6))
def delta(p):
    x,y=(a/1e6 for a in p)
    if 222<x<245 and y<143:return vec(-4,0)
    return vec(-6 if x>(222 if y<177 else 210) else 0,0)

def run(src,dst):
    b=k.LoadBoard(str(src));
    for f in b.GetFootprints():f.Move(delta(f.GetPosition()))
    for t in b.GetTracks():
        a,c=t.GetStart(),t.GetEnd();d,e=delta(a),delta(c)
        if d==e:t.Move(d)
        else:
            assert t.GetClass()=='PCB_TRACK';t.SetStart(a+d);t.SetEnd(c+e)
            if t.m_Uuid.AsString()=='d2026ba6-47ac-41f1-a352-7b4e49f3bd72':
                end=t.GetEnd();bend=vec(228,144);t.SetEnd(bend)
                u=t.Duplicate();u.SetUuid(k.KIID('4e816bab-350a-5121-9314-b98d63c9c1ea'));u.SetStart(bend);u.SetEnd(end);b.Add(u)
    for s in b.GetDrawings():
        if s.GetLayer()==k.Edge_Cuts:
            a,c=s.GetStart(),s.GetEnd();s.SetStart(a+delta(a));s.SetEnd(c+delta(c))
        else:
            s.Move(delta(s.GetPosition()))
            if s.GetClass()=='PCB_TEXT' and s.GetText().startswith('J401 CHG'):s.Move(vec(-1,-.8))
    for z in b.Zones():
        poly=z.Outline();assert poly.OutlineCount()==1
        for i,p in enumerate(list(poly.COutline(0).CPoints())):
            if p.x>=260e6:poly.SetVertex(i,p+vec(-6,0))
    b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(dst),b)
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('src',type=Path);ap.add_argument('dst',type=Path);a=ap.parse_args();run(a.src,a.dst)
