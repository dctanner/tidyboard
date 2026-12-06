"""Positive/negative check of native ECO scope, keyed by physical identities not only totals.
Usage: under KiCad 10, python3 delta.py BOARD_FROM_2272dff CURRENT_BOARD
"""
import collections,hashlib,json,sys
from pathlib import Path
import pcbnew as k
before,after=map(Path,sys.argv[1:]);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert sha(before)=='bdc0f75fa925b3d7b47888159d302c8653aaaf6d8ecff21a1de598cf059ae4af';b,n=map(lambda p:k.LoadBoard(str(p)),(before,after));pos='/battery/HARNESS_FUSED_POS';old={'/battery/FUSED_POS','/battery/RAW_POS'}
def refs(b):return {f.GetReference():f for f in b.GetFootprints()}
def normalized(name):return pos if name in old else name
def xy(p):return (p.x/1e6,p.y/1e6)
def pads(f):return sorted((p.m_Uuid.AsString(),p.GetNumber(),xy(p.GetPosition()),xy(p.GetDrillSize()),tuple(p.GetLayerSet().Seq()),[(p.GetShape(layer),xy(p.GetSize(layer))) for layer in p.GetLayerSet().CuStack()],normalized(p.GetNetname())) for p in f.Pads())
def fp(f):return (f.m_Uuid.AsString(),xy(f.GetPosition()),f.GetOrientationDegrees(),f.IsFlipped(),f.IsDNP(),f.GetFPIDAsString(),f.GetValue(),pads(f))
A,N=map(refs,(b,n));assert set(A)-set(N)=={'F201'} and not set(N)-set(A);assert all(fp(A[r])==fp(f) for r,f in N.items());assert N['J301'].IsDNP() and not N['F500'].IsDNP()
def tr(t):
 via=isinstance(t,k.PCB_VIA);return (t.m_Uuid.AsString(),t.GetClass(),normalized(t.GetNetname()),t.GetLayer(),xy(t.GetStart()),xy(t.GetEnd()),(t.GetDrillValue()/1e6 if via else t.GetWidth()/1e6), ((t.GetViaType(),t.TopLayer(),t.BottomLayer(),tuple((ly,t.GetWidth(ly)) for ly in t.GetLayerSet().CuStack())) if via else None))
a,c=(collections.Counter(tr(t) for t in board.GetTracks()) for board in (b,n));gone=list((a-c).elements());add=list((c-a).elements());assert len(gone)==6 and all(t[1:3]==('PCB_TRACK',pos) for t in gone);assert all(t[2]==pos for t in add);assert not any(p.GetNetname() in old for p in n.GetPads()) and not any(t.GetNetname() in old for t in n.GetTracks());assert [(t[1],t[6]) for t in add].count(('PCB_VIA',.45))==8
assert set((f.GetReference(),p.GetNumber()) for f in N.values() for p in f.Pads() if p.GetNetname()==pos)=={('J201','2'),('K301','11'),('R209','1'),('R210','1')}
expected=[(171.9,182.35),(171.9,173.15),(165.3,166.55),(162.75,166.55)];seg=[]
for ly,pts in [(k.F_Cu,expected),(k.B_Cu,expected),(k.In2_Cu,expected[:2]+[(169.9,171.15)])]:
 edges=[(r[4],r[5]) for r in add if r[1]=='PCB_TRACK' and r[3]==ly and r[6]==4];assert sorted(edges)==sorted(zip(pts,pts[1:]));seg.append(dict(layer=k.LayerName(ly),width_mm=4,points=pts))
assert len(add)==16
copper=tuple(n.GetEnabledLayers().CuStack());assert len(copper)==6
vias=[t for t in add if t[1]=='PCB_VIA']; assert len(vias)==8
assert all(t[6]==.45 and t[7]==(k.VIATYPE_THROUGH,k.F_Cu,k.B_Cu,tuple((ly,900000) for ly in copper)) for t in vias), 'added stitch diameter, drill or physical layer pair differs'
print(json.dumps(dict(board_sha256=sha(after),source_sha256=sha(before),sole_removed_ref='F201',unchanged_surviving_poses_and_padstacks=len(N),removed_legacy_segments=len(gone),new_traces=seg,new_900um_450um_through_vias_mm=[r[4] for r in add if r[1]=='PCB_VIA'],notes='Every other track and via retains its UUID, endpoints, layer, width/drill and reviewed net equivalence; input-sense branches remain downstream of harness fuse.'),indent=2))
