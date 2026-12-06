"""Export same-net actual sheet polygons, terminal XY and plated barrels for DC FEM.
No guessed plane lengths. Use KiCad 10 pcbnew against the saved/refilled joined PCB.
"""
from collections import defaultdict
import gzip,hashlib,json,sys
from pathlib import Path
import pcbnew as k
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));from fabstack import native
NETS={'+5V','GND','H1_VBUS','P0_VBUS','P0_CC1','P0_CC2','OCC1','OCC2'}
def export(board,out,*,nets=None,terminal_refs=None,all_occurrences=False):
 selected_nets=NETS if nets is None else set(nets);selected_refs=set(terminal_refs) if terminal_refs is not None else {'J611','J530','U500','U530','U22','U12','CN1','CN2','J102','J101','U11'}
 s=native(board);b=k.LoadBoard(str(board));LAY=list(b.GetEnabledLayers().CuStack());assert len(LAY)==len(s['layers']);bb=b.GetBoardEdgesBoundingBox();roi=[bb.GetLeft()/1e6-.1,bb.GetTop()/1e6-.1,bb.GetRight()/1e6+.1,bb.GetBottom()/1e6+.1]; planes=defaultdict(list); vias=[]; pins={}
 def xy(p):return (p.x/1e6,p.y/1e6)
 def rings(n,l,ps):
    def ring(c):return [xy(c.CPoint(i)) for i in range(c.PointCount())]
    for i in range(ps.OutlineCount()):planes[n+':'+str(l)].append([ring(ps.Outline(i))]+[ring(ps.Hole(i,j)) for j in range(ps.HoleCount(i))])
 for z in b.Zones():
    n=z.GetNetname()
    if n not in selected_nets:continue
    for i,l in enumerate(LAY):
        if z.IsOnLayer(l):rings(n,i,z.GetFilledPolysList(l))
 for t in b.GetTracks():
    n=t.GetNetname()
    if n not in selected_nets:continue
    if isinstance(t,k.PCB_VIA):
        vias.append([n,xy(t.GetPosition()),t.GetDrillValue()/1e6]);ll=[(i,l) for i,l in enumerate(LAY) if t.FlashLayer(l)]
    else:ll=[(LAY.index(t.GetLayer()),t.GetLayer())]
    for i,l in ll:
        a=k.SHAPE_POLY_SET();t.TransformShapeToPolygon(a,l,0,2000,k.ERROR_INSIDE);rings(n,i,a)
 for f in b.GetFootprints():
    for p in f.Pads():
        n=p.GetNetname()
        if n not in selected_nets:continue
        if p.GetAttribute()==k.PAD_ATTRIB_PTH:vias.append([n,xy(p.GetPosition()),min(p.GetDrillSize())/1e6]);
        for i,l in enumerate(LAY):
            if p.IsOnLayer(l) and p.FlashLayer(l):rings(n,i,p.GetEffectivePolygon(l))
        if f.GetReference() in selected_refs:
            # Component-side land (U500 is B-side PTH). Optional unique physical pad occurrence IDs for duplicate copper lands on a package pin.
            key=f.GetReference()+'.'+p.GetNumber();datum=[n,len(LAY)-1 if f.IsFlipped() else 0,xy(p.GetPosition())]
            if all_occurrences and key in pins and pins[key]!=datum:key+='@'+p.m_Uuid.AsString()
            pins[key]=datum
 th=s['copper_mm']
 with gzip.open(out,'wt') as f:json.dump(dict(sha256=hashlib.sha256(Path(board).read_bytes()).hexdigest(),stack=s['name'],roi_mm=roi,mm_center_depths=s['mm_center_depths_from_L1'],thickness=th,planes=planes,vias=vias,pins=pins),f,separators=(',',':'))
if __name__=='__main__':export(*sys.argv[1:])
