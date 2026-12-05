"""Compare native baseline/edited CAD: no deleted parts, changed net assignments or changed outer contour.
This *lane* attestation is not the combined-board whitelist. Print every changed track UUID/net.
"""
import sys,json
import pcbnew as k
from keyed_eco import BOARD
old=k.LoadBoard(sys.argv[1]);new=k.LoadBoard(str(BOARD));xy=lambda p:tuple(p);uuid=lambda x:x.m_Uuid.AsString()
def refs(b):return {f.GetReference():f for f in b.GetFootprints()}
def pinout(b):return sorted((p.GetParentFootprint().GetReference(),p.GetNumber(),p.GetNetname()) for p in b.GetPads() if p.GetNumber())
def profile(b):
 o=k.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(o,False) and o.OutlineCount()==1;ch=o.Outline(0);return sorted((xy(ch.CPoint(i)),xy(ch.CPoint((i+1)%ch.PointCount()))) for i in range(ch.PointCount()))
def shape(t):return (t.GetClass(),xy(t.GetStart()),xy(t.GetEnd()),xy(t.GetMid()) if isinstance(t,k.PCB_ARC) else None,t.GetLayer(),t.GetWidth(k.F_Cu) if isinstance(t,k.PCB_VIA) else t.GetWidth(),t.GetNetname())
a,z=refs(old),refs(new);assert a.keys()==z.keys() and pinout(old)==pinout(new) and profile(old)==profile(new);moved=[r for r in a if a[r].GetPosition()!=z[r].GetPosition()];assert set(moved)=={'J103','C530','R552'}
a={uuid(t):t for t in old.GetTracks()};z={uuid(t):t for t in new.GetTracks()};assert a.keys()==z.keys();changed={i:t.GetNetname() for i,t in z.items() if shape(t)!=shape(a[i])};assert set(changed.values())<={'GND','GPIO2','GPIO3','+3V3','P0_BULK','VBUS_EN'}
print(json.dumps(dict(baseline='dbadf3a',numbered_physical_lands=len(pinout(new)),same_external_segments=len(profile(new)),moved_footprints=sorted(moved),same_track_and_via_uuid_set=len(z),only_changed_copper_centerlines=changed),indent=2))
