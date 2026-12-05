"""Relocate the motor connector and power-return test land *inside* their
source cells, cutting only the explicit obsolete wires. routes.py rejoins all
loads. All positions are in the placed/native mechanical coordinate system.
"""
from compose import k

def reland(m,b):
    def coords(p):return tuple(v/1e6 for v in p)
    def at(r):return b.FindFootprintByReference(r).GetPosition()
    def to(r,p):
        f=b.FindFootprintByReference(r);delta=k.VECTOR2I(*(round(v*1e6) for v in p))-f.GetPosition();f.Move(delta);return delta
    gone=set()
    if m=='guard':
        old=at('TP901');d=to('TP901',(160,174.5))
        for t in b.GetTracks():
            if t.GetNetname()!='GND':continue
            a,c=[(v-old).EuclideanNorm()/1e6<1.05 for v in (t.GetStart(),t.GetEnd())]
            if a and c:t.Move(d)
            elif a or c:gone.add(t.m_Uuid.AsString())
    if m=='servo':
        pivot=at('J800');old=coords(pivot);d=k.VECTOR2I(117000000,169500000)-pivot
        def move(item):item.Rotate(pivot,k.EDA_ANGLE(90,k.DEGREES_T));item.Move(d)
        for ref in ('J800','D801'):move(b.FindFootprintByReference(ref))
        for t in b.GetTracks():
            pts=[(round(v.x/1e6-old[0],5),round(v.y/1e6-old[1],5)) for v in (t.GetStart(),t.GetEnd())]
            if t.GetNetname()=='/GND' and (4.2,4.1) in pts:move(t)
            elif t.GetNetname()=='/SERVO_DATA' and (5.6,.6) in pts:move(t)
            elif t.GetNetname()=='/SERVO_DATA' and (6.375,3.4) in pts:gone.add(t.m_Uuid.AsString())
            elif not isinstance(t,k.PCB_VIA) and t.GetWidth()==k.FromMM(1.6):gone.add(t.m_Uuid.AsString())
    return gone
