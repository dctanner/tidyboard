"""Fitting ECO on the joined board, before final refill. No DRC settings are changed.

Use apply(board) from the composer. The CLI writes only to a *separate* project.
Coordinates used for selection are relative to a source footprint's orientation.
"""
from pathlib import Path
import argparse, math, uuid
import pcbnew as k


def vector(x,y): return k.VECTOR2I(round(x*1e6),round(y*1e6))

class Frame:
    def __init__(self, f, source_angle):
        self.o=f.GetPosition(); a=math.radians(f.GetOrientationDegrees()-source_angle)
        self.c=math.cos(a); self.s=math.sin(a)
    def delta(self,x,y): return vector(self.c*x+self.s*y,-self.s*x+self.c*y)
    def local(self,p):
        v=p-self.o;return ((self.c*v.x-self.s*v.y)/1e6,(self.s*v.x+self.c*v.y)/1e6)

def apply(b):
    fp=b.FindFootprintByReference; tracks=list(b.GetTracks()); byid={t.m_Uuid.AsString():t for t in tracks}
    f=fp('J101'); fr=Frame(f,0); shift=fr.delta(.70,0)
    # Entire CLK/RX/TX terminal launch moves rigidly, including clock transition vias.
    # At x=163 source mm all six tracks are in horizontal, already-coupled straights.
    # Extend each by the same 0.70 mm; never approximate an imported arc or change pair gaps.
    stretched=[]; moved=[]
    for t in tracks:
        if t.GetNetname() not in {f'PCIE_{fn}_{p}' for fn in ('CLK','TX','RX') for p in 'PN'}:continue
        a,z=(fr.local(p) for p in (t.GetStart(),t.GetEnd())); cut=(163 if 'CLK' in t.GetNetname() else 156)-164.853
        if max(a[0],z[0])<=cut:continue
        if min(a[0],z[0])>cut:
            moved.append(t.m_Uuid.AsString());t.Move(shift)
        else:
            assert t.GetClass()=='PCB_TRACK' and abs(a[1]-z[1])<.00001
            stretched.append(t.GetNetname());
            if a[0]>cut:t.SetStart(t.GetStart()+shift)
            else:t.SetEnd(t.GetEnd()+shift)
    assert len(set(stretched))==len(stretched)==6 and len(moved)>48,(stretched,len(moved))
    # Pad-row local 5V pour and its three plane connections; move reference stitches with launch.
    for i in ('44899f4c-0ef4-4b70-b188-e1076c43c2d4','85e506d4-18c2-4a5e-8bc8-fcabdfafe789','ca58db8f-d79e-4aee-9b1e-d6236ca1d91a','aeda657e-960e-4e3e-9f88-f86c34cffccd','676e11c0-f3cb-4237-baf8-5c648d04fe2c','7f3d6abb-aa3d-4e1e-94a4-a1a46e1bf8a3','82f64211-525b-4a74-a0b3-291ae3850608'):
        byid[i].Move(shift)
    pour=[z for z in b.Zones() if z.GetNetname()=='+5V' and z.GetLayer()==k.B_Cu and z.GetBoundingBox().Contains(f.FindPadByNumber('2').GetPosition())];assert len(pour)==1;pour[0].Move(shift)
    def line(name,l,w,p,q,tag):
        t=k.PCB_TRACK(b); t.SetLayer(l);t.SetWidth(k.FromMM(w));t.SetNetCode(b.FindNet(name).GetNetCode());t.SetStart(p);t.SetEnd(q);t.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'tidyboard/fit-close/'+tag))));b.Add(t)
    for t in tracks:
        n=t.GetNetname()
        if n not in ('PCIE_PWR_EN','PCIE_NWAKE','PCIE_NCLKREQ','PCIE_NRESET'):continue
        a,z=(fr.local(p) for p in (t.GetStart(),t.GetEnd()));cut=158.5-164.853
        if max(a[0],z[0])<=cut:continue
        if isinstance(t,k.PCB_VIA):
            if a[1]<0:continue
            t.Move(shift)
        elif t.GetLayer() in (k.B_Cu,k.In2_Cu):
            if t.GetLayer()==k.In2_Cu:cut=159.5-164.853
            if max(a[0],z[0])<=cut:continue
            if min(a[0],z[0])>cut:t.Move(shift)
            else:
                assert t.GetClass()=='PCB_TRACK'
                if a[0]>cut:t.SetStart(t.GetStart()+shift)
                else:t.SetEnd(t.GetEnd()+shift)
    f.Move(shift)
    f=fp('R47');fr=Frame(f,90);v=fr.delta(-.36,0)
    for p in f.Pads():
        line(p.GetNetname(),f.GetLayer(),.2,p.GetPosition(),p.GetPosition()+v,'r47-'+p.GetNumber())
    f.Move(v)
    f=fp('C53');fr=Frame(f,-90);v=fr.delta(-1.05,.85)
    for p in f.Pads():
        vias=[t for t in tracks if isinstance(t,k.PCB_VIA) and t.GetPosition()==p.GetPosition() and t.GetNetCode()==p.GetNetCode()];assert len(vias)==1
        for t in tracks:
            if t.GetClass()=='PCB_TRACK' and t.GetNetCode()==p.GetNetCode():
                if t.GetStart()==p.GetPosition():t.SetStart(t.GetStart()+v)
                if t.GetEnd()==p.GetPosition():t.SetEnd(t.GetEnd()+v)
        vias[0].Move(v)
    f.Move(v)
    f=fp('C530');fr=Frame(f,180);f.Rotate(f.GetPosition(),k.EDA_ANGLE(90,k.DEGREES_T));f.Move(fr.delta(-5.2,2.4))
    t=byid['322bde18-7f35-4fba-9f5b-ea1059e1a3d2'];corner=fr.o+fr.delta(-3.98,-.50);t.SetEnd(corner)
    line('P0_BULK',k.F_Cu,t.GetWidth()/1e6,corner,f.FindPadByNumber('1').GetPosition(),'bulk')


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('input',type=Path);parser.add_argument('output',type=Path);a=parser.parse_args();assert a.input.resolve()!=a.output.resolve();b=k.LoadBoard(str(a.input));apply(b);b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(a.output),b)

if __name__=='__main__':main()
