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
    # At x=163 (CLK) / 156 (RX/TX) source mm both polarities are already-coupled straights.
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
    attach_models(b)
    # Move the low-speed I2C header itself, not the host bulk cap. A mere separation of the
    # original courtyards still left D530/J530 straight in the path of the harness.
    f=fp('J103');fr=Frame(f,180)
    def jp(x,y):return fr.o+fr.delta(x-146.402,y-91.5165)
    f.Rotate(f.GetPosition(),k.EDA_ANGLE(90,k.DEGREES_T));f.Move(fr.delta(-2.102,-10.8665))
    # Only these two obsolete low-speed terminal branches, each back to its first existing via.
    tails={'GPIO2':'223de0fc-8b5e-4e74-9bd1-52f025f87f36 a0285beb-3be1-4be1-bfc8-c285d8586a67 7d581abe-60d1-4d7a-b59c-8e5a04d62f09 2a71fbb5-a42c-43c1-a186-16aceeb5196a c2109a49-0b35-427f-9a2a-93f55426db76 6c63628b-bdfe-4afa-a338-c4053f7c20cc bea4d17a-6ec3-4cbb-b6b2-f2f684618bc1 74c09d6e-cd4b-4075-a438-458bf8c89748 06753a2a-a304-447d-96cc-8791a7c2294c ea7f8569-8af3-49b5-9daa-f6e93caeea24 4aff1c74-d4c6-47e8-822b-1e1bd15be758 7120ba07-6128-4945-b43a-d66b5ce0a838','GPIO3':'b85f6105-4b94-45a7-9a14-3dd1c1a11ed4 e80cf39c-bb85-4a41-ba12-0ed274d3586a b1cb1f7f-636d-4a0a-b67c-98ab2f56928e 6ba61142-3a25-46b1-92b4-37ea18149ed6 cf37e026-29e2-4052-a640-32126a4e8bb3 5a8e5b34-6426-4e5b-ba71-448bd14f010c de67bf50-7467-4020-9c0e-33092f4cb4c7 9a583ad4-bdff-4e3f-a083-a10eda22df22'}
    for n,ids in tails.items():
        for u in ids.split():
            t=byid[u];assert t.GetNetname()==n and t.GetLayer()==k.F_Cu;b.Remove(t)
    def via(n,where,tag):
        t=k.PCB_VIA(b);t.SetPosition(where);t.SetViaType(k.VIATYPE_THROUGH);t.SetWidth(k.FromMM(.60));t.SetDrill(k.FromMM(.30));t.SetNetCode(b.FindNet(n).GetNetCode());t.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'tidyboard/fit-close/'+tag))));b.Add(t)
    for num,path in {1:[(146.238,78.35)],5:[(141.712,83.34)],6:[(142.512,77.05)],2:[(147.5535,92.2195),(147.8035,90.4695),(145.438,80.35)],3:[(145.5665,106.1785),(147.8165,93.6785),(149.0665,92.4285),(148.5665,84.6785),(148.0665,83.9285),(147.0375,81.3505)],4:[(144.793,106.1355),(145.043,83.8855),(144.753,80.1055),(145.293,79.60),(146.043,79.8855),(146.8375,83.3505)]}.items():
        p=f.FindPadByNumber(str(num));n=p.GetNetname();pts=[jp(*v) for v in path];tag='J103-'+str(num);via(n,pts[-1],tag+'-via');line(n,k.F_Cu,.20,p.GetPosition(),pts[-1],tag+'-escape')
        for j,(v,w) in enumerate(zip(pts,pts[1:])):line(n,k.In3_Cu,.22,v,w,tag+'-'+str(j))
    f=fp('C530');fr=Frame(f,180);f.Move(fr.delta(0,.60));byid['322bde18-7f35-4fba-9f5b-ea1059e1a3d2'].SetEnd(f.FindPadByNumber('1').GetPosition())
    f=fp('R552');fr=Frame(f,180);p=f.FindPadByNumber('1');a=p.GetPosition();f.Move(fr.delta(-1.1,2.55));line('VBUS_EN',k.F_Cu,.20,a,p.GetPosition(),'enable-tap')


def attach_models(b):
    from importlib.util import module_from_spec, spec_from_file_location
    d=Path(__file__).resolve().parents[1]/'mechanical';spec=spec_from_file_location('fit_envelopes',d/'make_envelopes.py');mod=module_from_spec(spec);spec.loader.exec_module(mod)
    for f in b.GetFootprints():
        ref=f.GetReference();name=f.GetFPIDAsString().split(':')[-1];lib='${KICAD10_3DMODEL_DIR}/'
        if ref in mod.NAMES:
            fn=mod.NAMES[ref]+'-envelope.step';assert (d/fn).is_file(); path='${KIPRJMOD}/mechanical/'+fn
        elif ref in ('J102','J103') and f.GetValue()=='SM04B-SRSS-TB(LF)(SN)':
            path=lib+'Connector_JST.3dshapes/JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal.step'
        elif name in ('R0201','R0402','R0603','C0402','C0805'):
            t,size=name[0],name[1:];metric={'0201':'0603','0402':'1005','0603':'1608','0805':'2012'}[size]
            path=lib+('Resistor' if t=='R' else 'Capacitor')+f'_SMD.3dshapes/{t}_{size}_{metric}Metric.step'
        else:continue
        f.Models().clear();model=k.FP_3DMODEL();model.m_Filename=path;f.Add3DModel(model)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('input',type=Path);parser.add_argument('output',type=Path);a=parser.parse_args();assert a.input.resolve()!=a.output.resolve();b=k.LoadBoard(str(a.input));apply(b);b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(a.output),b)

if __name__=='__main__':main()
