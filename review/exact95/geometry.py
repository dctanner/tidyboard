"""Native pose, stack, and support comparison. Hull is a proxy, not stiffness or screw access."""
import json,sys,hashlib,itertools,math
from pathlib import Path
import pcbnew as k
from shapely.geometry import MultiPoint,Point
from sexpr import load,kid

def run(path):
    b=k.LoadBoard(str(path));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    f={p.GetReference():p for p in b.GetFootprints()};pos=lambda p:[round(k.ToMM(n),6) for n in p.GetPosition()]
    holes={r:pos(f[r]) for r in ['H1','H2','H3','H4']}; assert all(next(iter(f[r].Pads())).GetAttribute()==k.PAD_ATTRIB_NPTH and tuple(next(iter(f[r].Pads())).GetDrillSize())==(3200000,3200000) for r in holes)
    hull=MultiPoint(list(holes.values())).convex_hull;ed=[o for o in b.GetDrawings() if o.GetLayer()==k.Edge_Cuts]; pts=[p for e in ed for p in [e.GetStart(),e.GetEnd()]];box=[k.ToMM(n) for n in [min(p.x for p in pts),min(p.y for p in pts),max(p.x for p in pts),max(p.y for p in pts)]]
    stack=kid(kid(load(path),'setup'),'stackup'); sig=hashlib.sha256(repr(stack).encode()).hexdigest(); poses={r:[*pos(p),p.GetOrientationDegrees(),p.GetLayerName()] for r,p in f.items()};return dict(board_sha256=sha(path),native_edges=len(ed),round_arcs=len([e for e in ed if e.GetShape()==k.SHAPE_T_ARC]),bounds_mm=box,thickness_mm=k.ToMM(b.GetDesignSettings().GetBoardThickness()),stack_signature=sig,layers=b.GetCopperLayerCount(),footprints=len(f),via_count=sum(isinstance(v,k.PCB_VIA) for v in b.GetTracks()),mounts_mm=holes,support_hull_mm2=hull.area,connector_axis_to_support_hull_mm={r:round(hull.distance(Point(pos(f[r]))),2) for r in ('J201','J401','HDMI1','J530','J610','J611','J800')},poses=poses)
if __name__=='__main__':
    o={r:run(Path(p)) for r,p in zip(('fallback','relief','exact'),sys.argv[1:])};base=o['fallback']['poses'];ids=set(base)
    for r,d in o.items():
        poses=d.pop('poses');assert set(poses)==ids;d['poses_different_from_fallback']=sum(poses[k]!=base[k] for k in ids);assert d['stack_signature']==o['fallback']['stack_signature'] and d['layers']==6
    print(json.dumps(o,indent=2))
