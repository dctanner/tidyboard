"""Joined-only finishing pass on pre-host ECO CAD. No donor or zone deletions.
Apply after final_returns.py and other lanes' joined patches, before exact audits.
"""
from pathlib import Path
from copy import deepcopy
import os, uuid
import pcbnew as k
from sexpr import load,save,kids,kid,prop,q,val
D=Path(__file__).resolve().parents[1]
U='TPS22950CDDCR'; C='10TPB220ML'; R='ERA-2AEB6040X'
CK='Capacitor_Tantalum_SMD:CP_EIA-7343-31_Kemet-D'
CU='https://datasheet.lcsc.com/datasheet/pdf/28091a7f0f8179e4be09e1853d24bba5.pdf?productCode=C347545'
UU='https://www.ti.com/lit/ds/symlink/tps22950.pdf'
MAP={'1':('2','VIN'),'2':('3','GND'),'3':('1','ON'),'4':('6','FLT'),'5':('4','ILIM'),'6':('5','VOUT')}
VALUES={'U12':U,'R51':'604R 0.1%','C53':'220u 10V '+C}
PARTS={'U12':U,'C53':C,'R51':R}
def V(x,y):return k.VECTOR2I(round(x*1e6),round(y*1e6))
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'tidyboard/host-v1/'+s))
def fields(r):
    d={'Value':VALUES[r],'Manufacturer Part':PARTS[r],'Manufacturer':'Texas Instruments' if r=='U12' else 'Panasonic','Supplier Part':{'C53':'C347545','U12':'C7587833','R51':'C2074775'}[r], 'Supplier':'LCSC', 'LCSC Part Name':''}
    if r=='C53':d.update(Footprint=CK,Datasheet=CU)
    if r=='U12':d['Datasheet']=UU
    return d

def schematic():
    path=D/'usb31.kicad_sch'; sch=load(path); sp=D/'usb-argo-lib.kicad_sym'; lib=load(sp)
    for r in VALUES:
        s=next(a for a in kids(sch,'symbol') if val(prop(a,'Reference')[2])==r)
        assert val(prop(s,'Value')[2])!=VALUES[r],f'{r}: expected pre-ECO design'
        prev=kid(s,'lib_id')[1]; new=q('usb-argo-lib:'+PARTS[r]); kid(s,'lib_id')[1]=new
        sy=next(a for a in kids(kid(sch,'lib_symbols'),'symbol') if a[1]==prev); sy[1]=new
        unit=kid(sy,'symbol');unit[1]=q(PARTS[r]+'_1_0')
        for a in (s,sy):
            for n,v in fields(r).items():prop(a,n)[2]=q(v)
        if r=='U12':
            for pin in kids(unit,'pin'):
                n=kid(pin,'number'); n[1],name=MAP[val(n[1])];n[1]=q(n[1]);kid(pin,'name')[1]=q(name)
            for pin in kids(s,'pin'):pin[1]=q(MAP[val(pin[1])][0])
        ls=deepcopy(sy);ls[1]=q(PARTS[r]);lib.append(ls)
    save(path,sch);save(sp,lib)

def board():
    path=D/'tidyboard.kicad_pcb';b=k.LoadBoard(str(path));fp=b.FindFootprintByReference
    u=fp('U12');assert u.GetValue()=='AP22653W6-7';cc=fp('C53');r=fp('R51')
    nets={p.GetNumber():(p.GetNet(),p.GetPinType()) for p in u.Pads()}; pos={p.GetNumber():p.GetPosition() for p in u.Pads()};nets['4'][0].SetNetname('unconnected-(U12-FLT-Pad6)')
    u.Move(V(0,-.95));u.SetValue(U);r.SetValue(VALUES['R51']);
    for old,(n,name) in MAP.items():
        p=u.FindPadByNumber(n);p.SetNet(nets[old][0]);p.SetPinType(nets[old][1]);p.SetPinFunction(name)
    # Retain the attach-enable VIP and its inner continuation; dogleg around VIN.
    gate=pos['3'];end=u.FindPadByNumber('1').GetPosition()
    def stroke(a,z,lay,net,width,id):
        t=k.PCB_TRACK(b);t.SetLayer(lay);t.SetNetCode(net);t.SetWidth(round(width*1e6));t.SetStart(a);t.SetEnd(z);t.SetUuid(k.KIID(uid(id)));b.Add(t);return t
    # Old 200um VBUS sense trace passed through the new ON pin; rejoin its two existing vias on L4.
    vs=[t for t in b.GetTracks() if t.GetLayer()==k.F_Cu and not isinstance(t,k.PCB_VIA) and t.GetNetname()=='H1_VBUS' and 155e6<=t.GetStartX()<159e6 and 103e6<t.GetStartY()<105e6]; assert len(vs)==5,len(vs)
    for t in vs:b.Remove(t)
    pathpts=[gate,V(155.45,107.2365),V(155.22,107.0065),V(155.22,104.6165),V(155.45,104.3865),end]
    for i,(a,z) in enumerate(zip(pathpts,pathpts[1:])):stroke(a,z,k.F_Cu,nets['3'][0].GetNetCode(),.2,'gate'+str(i))
    pts=[V(155.39,103.237),V(155.54,104.337),V(155.59,104.387),V(157.99,104.387),pos['6']]
    for i,(a,z) in enumerate(zip(pts,pts[1:])):stroke(a,z,k.In3_Cu,nets['6'][0].GetNetCode(),.2,'sense'+str(i))
    cin=fp('C51');cin.SetPosition(V(160.7,108.1));
    vconn=fp('C603');vconn.Move(V(-.45,1.9));
    for p in vconn.Pads():
        x=164.575 if p.GetNumber()=='2' else 161.625
        # Keep the paired feeding vias connected across their former terminal.
        if p.GetNumber()=='1':stroke(V(x-.36,114),V(x+.36,114),k.F_Cu,p.GetNetCode(),.55,'c603-bridge')
        stroke(V(x,114),p.GetPosition(),k.F_Cu,p.GetNetCode(),.65,'c603'+p.GetNumber())
    for t in list(b.GetTracks()):
        if isinstance(t,k.PCB_VIA) and t.GetPosition() in (V(156.9675,103.3495),V(156.2475,103.3495)):b.Remove(t)
    for p in cin.Pads():
        v=k.PCB_VIA(b);v.SetUuid(k.KIID(uid('cin'+p.GetNumber())));v.SetDrill(280000);v.SetWidth(550000);v.SetPosition(p.GetPosition()+V(0,.36 if p.GetNumber()=='2' else 0));v.SetNetCode(p.GetNetCode());b.Add(v)
    # 7343 D package: use the same candidate library ID as C530, preserve old C53 UUID/path.
    name=CK.split(':')[1]; c=k.FootprintLoad(str(Path(os.environ['KICAD10_FOOTPRINT_DIR'])/'Capacitor_Tantalum_SMD.pretty'),name);c.SetReference('C53');c.SetFPIDAsString(CK);c.SetValue(VALUES['C53']);c.SetUuid(cc.m_Uuid);c.SetPath(cc.GetPath());c.SetPosition(V(160.0,111.75));c.SetOrientationDegrees(0);c.Reference().SetVisible(False);c.Value().SetVisible(False)
    g=cc.GetParentGroup();old={p.GetNumber():(p.GetNetCode(),p.GetPosition(),p.m_Uuid) for p in cc.Pads()}
    for fld in cc.GetFields():
        if fld.GetName() in fields('C53') and not c.HasField(fld.GetName()):c.SetField(fld.GetName(),fld.GetText());c.GetField(fld.GetName()).SetVisible(False)
    for item in c.GetFields():item.SetUuid(k.KIID(uid('c53-field-'+item.GetName())))
    for i,item in enumerate(c.GraphicalItems()):item.SetUuid(k.KIID(uid('c53-graphic-'+str(i))))
    if g:g.RemoveItem(cc)
    b.Remove(cc);cc.thisown=False;b.Add(c)
    if g:g.AddItem(c)
    for p in c.Pads():
        n=p.GetNumber();net,xy,uu=old[n];p.SetNetCode(net);p.SetUuid(uu)
        if n=='2':next(t for t in b.GetTracks() if isinstance(t,k.PCB_VIA) and t.GetPosition()==xy).SetPosition(p.GetPosition()+V(-.52,-.9))
        else:stroke(p.GetPosition(),xy,k.F_Cu,net,.65,'cap'+n)
    for ref,f in [('U12',u),('C53',c),('R51',r)]:
        for n,v in fields(ref).items():
            if n not in ('Footprint','Value') and f.HasField(n):f.GetField(n).SetText(v)
    k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(path),b,True)
if __name__=='__main__':board();schematic()
