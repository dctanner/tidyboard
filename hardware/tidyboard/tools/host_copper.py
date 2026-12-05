"""Export same-net actual sheet polygons, terminal XY and plated barrels for DC FEM.
No guessed plane lengths. Use KiCad 10 pcbnew against the saved/refilled joined PCB.
"""
from collections import defaultdict
import gzip,hashlib,json,sys
from pathlib import Path
import pcbnew as k
from sexpr import load,kid,kids,val
NETS={'+5V','GND','H1_VBUS','P0_VBUS','P0_CC1','P0_CC2','OCC1','OCC2'}
LAY=[k.F_Cu,k.In1_Cu,k.In2_Cu,k.In3_Cu,k.In4_Cu,k.B_Cu]
def export(board,out):
 b=k.LoadBoard(str(board)); planes=defaultdict(list); vias=[]; pins={}
 def xy(p):return (p.x/1e6,p.y/1e6)
 def rings(n,l,ps):
    def ring(c):return [xy(c.CPoint(i)) for i in range(c.PointCount())]
    for i in range(ps.OutlineCount()):planes[n+':'+str(l)].append([ring(ps.Outline(i))]+[ring(ps.Hole(i,j)) for j in range(ps.HoleCount(i))])
 for z in b.Zones():
    n=z.GetNetname()
    if n not in NETS:continue
    for i,l in enumerate(LAY):
        if z.IsOnLayer(l):rings(n,i,z.GetFilledPolysList(l))
 for t in b.GetTracks():
    n=t.GetNetname()
    if n not in NETS:continue
    if isinstance(t,k.PCB_VIA):
        vias.append([n,xy(t.GetPosition()),t.GetDrillValue()/1e6]);ll=[(i,l) for i,l in enumerate(LAY) if t.FlashLayer(l)]
    else:ll=[(LAY.index(t.GetLayer()),t.GetLayer())]
    for i,l in ll:
        a=k.SHAPE_POLY_SET();t.TransformShapeToPolygon(a,l,0,2000,k.ERROR_INSIDE);rings(n,i,a)
 for f in b.GetFootprints():
    for p in f.Pads():
        n=p.GetNetname()
        if n not in NETS:continue
        if p.GetAttribute()==k.PAD_ATTRIB_PTH:vias.append([n,xy(p.GetPosition()),min(p.GetDrillSize())/1e6]);
        for i,l in enumerate(LAY):
            if p.IsOnLayer(l) and p.FlashLayer(l):rings(n,i,p.GetEffectivePolygon(l))
        if f.GetReference() in ('J611','J530','U500','U530','U22','U12','CN1','CN2','J102','J101','U11'):
            # Component-side land (U500 is B-side PTH).
            pins[f.GetReference()+'.'+p.GetNumber()]=[n,5 if f.IsFlipped() else 0,xy(p.GetPosition())]
 stack=kid(kid(load(board),'setup'),'stackup');th=[float(kid(v,'thickness')[1]) for v in kids(stack,'layer') if val(v[1]).endswith('.Cu')];assert th==[.035,.0152,.0152,.0152,.0152,.035]
 with gzip.open(out,'wt') as f:json.dump(dict(sha256=hashlib.sha256(Path(board).read_bytes()).hexdigest(),thickness=th,planes=planes,vias=vias,pins=pins),f,separators=(',',':'))
if __name__=='__main__':export(*sys.argv[1:])
