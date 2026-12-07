"""Add a bounded parallel +5V sheet on the routed signal/power layer In2, using existing +5V through-vias. Never change a GND plane, schematic connection, setting, current, boundary or original foil shape definition. Run on private copy, examine actual plotted copper and 2-density model before adoption."""
from geometry import *
import sys,os
src,dst,mode=sys.argv[1:];b=k.LoadBoard(src);z0=next(z for z in b.Zones() if z.GetZoneName()=='Two protected radial host feeds');z=k.ZONE(z0);z.SetUuid(k.KIID(uid('parallel protected VBUS feeder '+mode)));z.SetLayer(k.In2_Cu);z.SetAssignedPriority(0);z.SetZoneName('Protected host feeder parallel sheet '+mode);z.UnFill();b.Add(z)
if mode!='shadow':
 ext=float(mode.split(':')[0]);g=s.union_all(list(polys(z.Outline()))).buffer(ext,join_style='round').simplify(.03);o=z.Outline();o.RemoveAllContours();o.NewOutline();
 for x,y in list(g.exterior.coords)[:-1]:o.Append(vec((x,y)))
if ':' in mode:
 layer=mode.split(':')[1];dest={'west':k.F_Cu,'front':k.F_Cu,'back':k.B_Cu,'in3':k.In3_Cu}[layer];zz=k.ZONE(z);zz.SetUuid(k.KIID(uid('surface VBUS sheet '+mode)));zz.SetLayer(dest);zz.SetZoneName('Protected host feeder '+layer+' sheet');zz.SetAssignedPriority(1);zz.UnFill();b.Add(zz)
 if layer=='west':
  g=s.union_all(list(polys(zz.Outline()))).intersection(s.box(98,102,149.5,149));o=zz.Outline();o.RemoveAllContours();o.NewOutline()
  for x,y in list(g.exterior.coords)[:-1]:o.Append(vec((x,y)))
k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(dst,b);print(mode,[(g.bounds,round(g.area,2)) for g in polys(z.GetFilledPolysList(k.In2_Cu))]);
