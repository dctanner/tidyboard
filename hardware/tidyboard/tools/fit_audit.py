"""Independent checks on the PCIe length-matched fitting ECO and the vendor display claims."""
from collections import Counter,defaultdict
from pathlib import Path
import argparse,json,math,hashlib,xml.etree.ElementTree as ET
import pcbnew as k
D=Path(__file__).resolve().parents[1];ROOT=D.parents[1]

def audit_pcie(source,actual):
    """Return UUID whitelist *after* checking geometry/net/layer/width/drill; allow rigid carrier pose."""
    s=source.FindFootprintByReference('CN2');f=actual.FindFootprintByReference('CN2');angle=math.radians(f.GetOrientationDegrees()-s.GetOrientationDegrees());c=math.cos(angle);sn=math.sin(angle);p=s.GetPosition();q=f.GetPosition()
    ts={t.m_Uuid.AsString():t for t in actual.GetTracks()};changed=set();extension=Counter();rigid=Counter()
    for a in source.GetTracks():
        n=a.GetNetname();
        if not n.startswith('PCIE_'):continue
        u=a.m_Uuid.AsString()
        if u not in ts:
            # Only six reviewed sub-lands vanished during the post-fit process cleanup.
            # Test their *physical* transformed copper coverage, not merely their UUID.
            from process_redundant import covered
            fixed={'b66aa278-5dd5-4739-b2ca-1ab2dffa26d1','13311d58-8346-41d7-bfd0-e839198d248e','714eeb1e-3bde-4d65-8122-da93516b50ef'};shift={'52fdc9bf-690a-4022-949d-d7ccb0cceae1','59ba4b8d-e9f5-4609-ba99-872634872465','12be6d73-55b5-48fe-a22d-2cd594030325'}
            assert u in fixed|shift and abs(angle)<1e-8 and q==p,(n,u)
            if u in shift:a.Move(k.VECTOR2I(700000,0));changed.add(u)
            assert covered(a,[*actual.GetPads(),*ts.values()]),(n,u);continue
        b=ts[u];assert n==b.GetNetname() and type(a)==type(b) and tuple(a.GetLayerSet().Seq())==tuple(b.GetLayerSet().Seq()),(n,u)
        via=isinstance(a,k.PCB_VIA);assert (a.GetWidth(k.F_Cu)==b.GetWidth(k.F_Cu) and a.GetDrillValue()==b.GetDrillValue()) if via else a.GetWidth()==b.GetWidth()
        hs=n.endswith(('_N','_P'));cut=(163 if n.startswith('PCIE_CLK_') else 156) if hs else (159.5 if a.GetLayer()==k.In2_Cu else 158.5)
        def shifted(pt):return pt.x>cut*1e6 and (hs or ((not via and a.GetLayer() in (k.B_Cu,k.In2_Cu)) or via and pt.y>=93.164e6))
        for ga,gb in [(a.GetStart(),b.GetStart()),(a.GetEnd(),b.GetEnd())]+([(a.GetMid(),b.GetMid())] if isinstance(a,k.PCB_ARC) else []):
            v=ga-p;dx=v.x+(700000 if shifted(ga) else 0);x=q.x+c*dx+sn*v.y;y=q.y-sn*dx+c*v.y
            assert math.hypot(x-gb.x,y-gb.y)<4,(n,u,x,y,tuple(gb)) # integer rounding after rotation/STEP path roundtrip
        if shifted(a.GetStart()) or shifted(a.GetEnd()):changed.add(u)
        if hs:
            if shifted(a.GetStart())!=shifted(a.GetEnd()):
                assert a.GetClass()=='PCB_TRACK' and a.GetStart().y==a.GetEnd().y;extension[n]+=1
                assert abs(b.GetLength()-a.GetLength()-700000)<4
            elif shifted(a.GetStart()):rigid[n]+=1
    assert len(extension)==6 and set(extension.values())=={1} and set(rigid)==set(extension),(extension,rigid)
    return changed


def vendor_display(vendor,integrated,xml=None):
    """Independently compare copper endpoint and (if supplied) native schematic netlist membership."""
    fs={f.GetReference():f for f in vendor.GetFootprints()};fpcs={r for r,f in fs.items() if 'FPC-SMD' in f.GetFPIDAsString()}
    assert fpcs=={'DPHY1','DPHY2','PCIe'}
    for r,family in [('DPHY1','MIPI0_'),('DPHY2','MIPI1_'),('PCIe','PCIE_')]:
        assert any(p.GetNetname().startswith(family) for p in fs[r].Pads()),r
    def ends(b):
        nets=defaultdict(set)
        for f in b.GetFootprints():
            for p in f.Pads():
                if p.GetNetname().startswith(('HDMI0_','HDMI1_')):nets[p.GetNetname()].add((f.GetReference(),p.GetNumber()))
        return nets
    e=ends(vendor);assert ends(integrated)==e and len(e)==24,e
    assert all({r for r,p in s}==({'CN2','HDMI1'} if n.startswith('HDMI0_') else {'CN2'}) and len(s)==(2 if n.startswith('HDMI0_') else 1) for n,s in e.items()),e
    if xml:
        nets={n.get('name'):{(node.get('ref'),node.get('pin')) for node in n.findall('node')} for n in ET.parse(xml).findall('.//nets/net') if n.get('name').startswith(('HDMI0_','HDMI1_'))};assert nets==e
    return {n:sorted('.'.join(p) for p in s) for n,s in sorted(e.items())}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('board');p.add_argument('--vendor-xml',type=Path);args=p.parse_args();a=k.LoadBoard(args.board);v=k.LoadBoard(str(ROOT/'vendor/argo-v2/KiCad/argo-v2.kicad_pcb'));s=k.LoadBoard(str(D.parent/'carrier/carrier.kicad_pcb'));print(json.dumps(dict(audited_pcie_changed=len(audit_pcie(s,a)),hdmi=vendor_display(v,a,args.vendor_xml)),indent=2))
