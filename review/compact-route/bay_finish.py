"""Snap U530 bias and the broad internal 5V tie back to registered electrodes.
Restore the two THT/land-adjacent via offsets indicated by actual copper films.
"""
from pathlib import Path
import sys,pcbnew as k
src,B=map(lambda x:Path(x).resolve(),sys.argv[1:]);s=k.LoadBoard(str(src));b=k.LoadBoard(str(B));T=lambda b:{t.m_Uuid.AsString():t for t in b.GetTracks()};orig,ts=T(s),T(b);F=lambda b,r:b.FindFootprintByReference(r);V=lambda x,y:k.VECTOR2I(round(x*1e6),round(y*1e6));
assert ts['6467a8d7-e668-5b3e-9ad4-bb1656eb3896'].GetEnd()==V(146.54551,147.56075);ts['6467a8d7-e668-5b3e-9ad4-bb1656eb3896'].SetEnd(V(146.48,146.80));ts['3cb7d665-c0bf-434f-959d-dba4673c0805'].SetEnd(F(b,'U530').FindPadByNumber('2').GetPosition()+V(.3158,0));k.SaveBoard(str(B),b)
