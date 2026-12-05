"""Generate conservative 0.5-mm interference rasters of immutable sections.
Optional for floorplan exploration; native KiCad refill, DRC and plotted CAM
remain authoritative. Reserve plated component tails on both faces. Power
zone overlap is not treated as free area. Called with an ignored output dir.
"""
import sys,os
from pathlib import Path
from compose import file,k
import numpy as np
from PIL import Image,ImageDraw
sources={'battery':(35,35,106,78),'guard':(0,0,60,38),'rail5':(0,0,32,24),'servo12':(0,0,39,30),'servo':(100,80,30,21)}
if os.environ.get('COMPACT_CELLS'):
    from battery_cells import make
    sources.pop('battery');sources={'protect':(34,34,53,75),**sources,'charge':(75,66,64,45),'select':(81,42,45,46)}
# Keep all power copper where present; the global GND layers and pour refill
# around unrelated copper, so no need to treat their original outline as solid.
def mask(m):
    x,y,w,h=sources[m];b=make(m)[0] if m in ('protect','charge','select') else k.LoadBoard(str(file(m,'pcb')));r=2
    layers=[k.F_Cu,k.In1_Cu,k.In2_Cu,k.B_Cu];imgs=[Image.new('1',(int(w*r),int(h*r))) for i in range(6)]
    def draw(i,pts):ImageDraw.Draw(imgs[i]).polygon([(round((px-x)*r-.5),round((py-y)*r-.5)) for px,py in pts],fill=1)
    def poly(i,obj):
        for n in range(obj.OutlineCount()):
            o=obj.Outline(n);pts=[tuple(v/1e6 for v in o.CPoint(j)) for j in range(o.PointCount())];
            if len(pts)>2:draw(i,pts)
    for f in b.GetFootprints():
        through=any(p.GetDrillSize().x for p in f.Pads()); cr=f.GetCourtyard(f.GetLayer());bb=cr.BBox() if cr.OutlineCount() else f.GetBoundingBox(False,False)
        pts=[(bb.GetLeft()/1e6,bb.GetTop()/1e6),(bb.GetRight()/1e6,bb.GetTop()/1e6),(bb.GetRight()/1e6,bb.GetBottom()/1e6),(bb.GetLeft()/1e6,bb.GetBottom()/1e6)]
        draw(4 if f.GetLayer()==k.F_Cu else 5,pts)
        if through:draw(5 if f.GetLayer()==k.F_Cu else 4,pts)
    for t in [*b.GetPads(),*b.GetTracks()]:
        for i,l in enumerate(layers):
            if not t.IsOnLayer(l):continue
            p=k.SHAPE_POLY_SET();t.TransformShapeToPolygon(p,l,130000,20000,k.ERROR_OUTSIDE);poly(i,p)
    for z in b.Zones():
        if z.GetNetname() not in ('GND','/GND') and z.GetLayer() in layers:poly(layers.index(z.GetLayer()),z.Outline())
    return np.stack([np.array(im) for im in imgs]);
if __name__=='__main__':
    out=Path(sys.argv[1]);out.mkdir(exist_ok=True);masks={m:mask(m) for m in sources};
    for m,v in masks.items():np.save(out/(m+'.npy'),v)
