"""Can an artwork primitive be omitted without changing the plotted copper?

Conservative same-layer polygon differences: subject rounded OUT, coverage IN.
No zones, X2 names as bridges, DRC exclusions, or aggregate area thresholds.
"""
import pcbnew as k

def covered(track, candidates):
    if isinstance(track,k.PCB_VIA): return False
    layer=track.GetLayer(); box=track.GetBoundingBox()
    subj=k.SHAPE_POLY_SET();track.TransformShapeToPolygon(subj,layer,0,50,k.ERROR_OUTSIDE)
    if subj.IsEmpty():raise ValueError('empty reference shape')
    for obj in candidates:
        if obj.m_Uuid==track.m_Uuid or obj.GetNetname()!=track.GetNetname() or not obj.IsOnLayer(layer) or not obj.GetBoundingBox().Intersects(box):continue
        land=k.SHAPE_POLY_SET();obj.TransformShapeToPolygon(land,layer,0,50,k.ERROR_INSIDE)
        subj.BooleanSubtract(land)
        if subj.IsEmpty():return True
    return False

# Converted source has two genuine micron-scale differential spurs off intact
# two-way junctions and a low-speed LED spur. Never excuse a through segment.
SPURS = {'0786d264-a6e8-4e77-92f0-7d2b6f33a82b':('CRX1_N',4600),
         '999db2a3-3d03-47cf-80c5-f5a9c9cf39f0':('USB31_D_N',12100),
         '02c3ee2e-719a-408d-92f5-399813771c68':('LED_NPWR',87000)}

def spur(t,candidates):
    spec=SPURS.get(t.m_Uuid.AsString())
    if not spec or t.GetNetname()!=spec[0] or t.GetLength()>spec[1]:return False
    counts=[sum(1 for o in candidates if o.m_Uuid!=t.m_Uuid and not isinstance(o,k.PCB_VIA) and o.GetNetname()==t.GetNetname() and o.GetLayer()==t.GetLayer() and o.GetWidth()==t.GetWidth() and p in (o.GetStart(),o.GetEnd())) for p in [t.GetStart(),t.GetEnd()]]
    return min(counts)==0 and max(counts)>=2
