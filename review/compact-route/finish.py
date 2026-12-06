"""Final wide-candidate native copper tie-ins at J800, U530, In2 and the GND test land.
All edits retain copper widths and drills. Refill and DRC required afterwards.
"""
import sys,json
from pathlib import Path
import pcbnew as k
P=Path(sys.argv[1]);b=k.LoadBoard(str(P));tr={t.m_Uuid.AsString():t for t in b.GetTracks()};v=lambda x,y:k.VECTOR2I(round(x*1e6),round(y*1e6));
def put(u,end,old,new):
 t=tr[u];get=t.GetEnd if end else t.GetStart;set_=t.SetEnd if end else t.SetStart;assert get()==v(*old),(u,str(get()));set_(v(*new))
put('b757e0bb-a9e5-5d62-9dd2-fa01f3636d17',False,(170.28207,137.55),(170.17520,137.34506))
put('3cb7d665-c0bf-434f-959d-dba4673c0805',True,(172.78037,123.025),(172.58708,121.80399))
put('6467a8d7-e668-5b3e-9ad4-bb1656eb3896',True,(146.17865,147.56068),(146.12,146.72))
f=b.FindFootprintByReference('TP901');p=f.GetPosition();assert p==v(165.70644,136.40722);dv=v(-.55,.48);f.Move(dv)
# TP901 is a 3 mm GND land. Translate just the flash, not the via farm:
# its unchanged stitched anchor is still inside the pad, 0.73 mm off center.
k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(P),b)
