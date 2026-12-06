"""Carve an isolated 0.09635 mm² B.Cu tongue from the U510 zone boundary.
The island has no electrical identity in compiled six-foil/two-drill graph;
no connected current path/track is removed. No altered rule or parser exemption.
"""
from pathlib import Path
import pcbnew as k,shapely as s,sys
B=Path(sys.argv[1]).resolve();b=k.LoadBoard(str(B));z,=[z for z in b.Zones() if z.m_Uuid.AsString()=='88ac9568-b2b9-525d-8e12-2008641174b1'];assert list(z.GetLayerSet().CuStack())==[k.B_Cu];poly=lambda c:s.Polygon([(c.CPoint(j).x/1e6,c.CPoint(j).y/1e6)for j in range(c.PointCount())]);ps=z.GetFilledPolysList(k.B_Cu);g,=[g for j in range(ps.OutlineCount()) if (g:=poly(ps.COutline(j))).covers(s.Point(160.,128.02))];assert .095<g.area<.098;o=z.Outline();assert o.OutlineCount()==1 and not o.HoleCount(0);base=poly(o.COutline(0));cut=base.difference(g.buffer(.12,join_style='mitre'));assert cut.geom_type=='Polygon';o.RemoveAllContours();o.NewOutline();
for x,y in list(cut.exterior.coords)[:-1]:o.Append(round(x*1e6),round(y*1e6))
for i,h in enumerate(cut.interiors):
 o.NewHole(0)
 for x,y in list(h.coords)[:-1]:o.Append(round(x*1e6),round(y*1e6),0,i)
print('neutral orphan bounds and area, zone limits changed area',g.bounds,g.area,base.area-cut.area);k.SaveBoard(str(B),b)
