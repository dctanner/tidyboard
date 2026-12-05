"""Placement-independent edits, shared by board postprocessor and independent library master."""
import pcbnew as k
from clearance import pt

REFS=('SW3','J530','J611')

def edit_lands(ref,fp):
    pad=fp.FindPadByNumber
    if ref=='J611':
        # Fixed 0.40-mm tools; never shrink, substitute vias or move the row.
        for i in range(1,13):
            p=pad('B'+str(i));assert tuple(p.GetDrillSize())==(400000,400000);p.SetSize(pt((.70,.70)))
        p=pad('4');assert tuple(p.GetDrillSize())==(600000,1200000);p.SetSize(pt((.96,1.52)))
        # Center B3 on nominal same-row 0.80 mm pitch (fix 0.5 um rounding).
        p=pad('B3');q=(pad('B2').GetPosition()+pad('B5').GetPosition())/2;assert (q-p.GetPosition()).EuclideanNorm()<=1000;p.SetPosition(q)
        # Direct GND copper is physical metal, not a lower minimum spoke count.
        for s in ['1','B1','B12']:pad(s).SetLocalZoneConnection(k.ZONE_CONNECTION_FULL)
    elif ref=='SW3':
        for p in fp.Pads():
            if p.GetNumber()=='4' and p.GetAttribute()==k.PAD_ATTRIB_PTH:
                assert tuple(p.GetDrillSize())==(400000,900000);p.SetSize(pt((.72,1.22)));p.SetLocalClearance(k.FromMM(.165))
    elif ref=='J530':
        # Keep GCT's 0.60 x 1.15 lands and NPTH datums; round only the corners.
        for s in ['A1','A12','B1','B12']:
            p=pad(s);assert tuple(p.GetSize())==(600000,1150000);p.SetRoundRectRadiusRatio(.36)
    else:raise ValueError(ref)
    for p in fp.Pads():
        if p.GetAttribute()==k.PAD_ATTRIB_NPTH:p.SetLocalClearance(k.FromMM(.205))
