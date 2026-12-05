"""Find and install native top silk legends; constrain against body, holes and plotted features.
Distances in board mm, no CAD rule changes. Full connector view is from PCB component side.
"""
import math
from shapely.geometry import box,Polygon
from shapely.ops import unary_union
from shapely.prepared import prep
import pcbnew as k
from keyed_eco import BOARD,uid,pt
LABELS={'J103':'J103 I2C 3V3\n1 GND  2 3V3\n3 SDA  4 SCL','J102':'J102 FAN 5V\n1 +5   2 PWM\n3 GND 4 TACH','J610':'J610 SERVICE\nVBUS ISOLATED','J611':'J611 HOST SS','J530':'J530 HOST HS','J202':'J202 3S TAPS\n1 B-  2 C1+\n3 C2+  4 B+','J401':'J401 CHG 15V\n1 +15  2 GND','J203':'J203 PROBES\n1 CHG  2 GND\n3 BMS  4 B-','SW900':'SW900 ARM\nNOT E-STOP','J800':'J800 SERVO\n1 GND  2 +12\n3 DATA'}
def bounds(bb):return box(*[v/1e6 for v in (bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())]);
def apply(b):
 f=b.FindFootprintByReference('R552');move=pt(0,1.15)
 for p in f.Pads():
  a=p.GetPosition();ts=[t for t in b.GetTracks() if a in (t.GetStart(),t.GetEnd()) and t.GetLayer()==k.F_Cu];assert len(ts)==(0 if p.GetNetname()=='GND' else 1)
  for t in ts:(t.SetStart if t.GetStart()==a else t.SetEnd)(a+move)
 f.Move(move)
 # Native outline only; interior cutouts also covered by drilled pad bboxes. Test against
 # actual package/fab extents, not just DRC's ink-over-mask rule (ink under bodies is useless).
 outline=k.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(outline,False) and outline.OutlineCount()==1;ch=outline.Outline(0);inside=prep(Polygon([tuple(v/1e6 for v in ch.CPoint(i)) for i in range(ch.PointCount())]).buffer(-.45));obs=[]
 for f in b.GetFootprints():
  if not f.IsFlipped():obs.append(bounds(f.GetBoundingBox(False,False)))
  for p in f.Pads():
   if p.GetDrillSize().x:obs.append(bounds(p.GetBoundingBox()))
  for g in [*f.GetFields(),*f.GraphicalItems()]:
   if g.GetLayer()==k.F_SilkS and (not hasattr(g,'IsVisible') or g.IsVisible()):obs.append(bounds(g.GetBoundingBox()))
 for g in b.GetDrawings():
  if g.GetLayer()==k.F_SilkS:obs.append(bounds(g.GetBoundingBox()))
 obstacle=prep(unary_union(obs).buffer(.18));placed=[]
 badges={r:r+':1' for r in ('J103','J102','J202','J203','J401','J800')}
 for entry,(r,label) in enumerate([*badges.items(),*LABELS.items()]):
  f=b.FindFootprintByReference(r);anchor=f.FindPadByNumber('1') if entry<len(badges) else f;fx=anchor.GetPosition().x/1e6;fy=anchor.GetPosition().y/1e6
  t=k.PCB_TEXT(b);t.SetText(label);t.SetTextSize(pt(.83,.83));t.SetTextThickness(130000);t.SetLayer(k.F_SilkS);t.SetUuid(k.KIID(uid('silk '+label)))
  best=None
  for rot in (0,90):
   t.SetTextAngle(k.EDA_ANGLE(rot,k.DEGREES_T));t.SetPosition(pt(0,0));bb=bounds(t.GetBoundingBox()).bounds
   for dx,dy in sorted(((x*.5,y*.5) for x in range(-48,49) for y in range(-48,49)),key=lambda a:math.hypot(*a)):
    dist=math.hypot(dx,dy)+rot/220
    if best and dist>=best[0]:break
    x,y=fx+dx,fy+dy;g=box(x+bb[0],y+bb[1],x+bb[2],y+bb[3]);
    if entry<len(badges) and any(math.hypot(x-p.GetX()/1e6,y-p.GetY()/1e6)<=math.hypot(dx,dy)+.1 for p in f.Pads() if p.GetNumber() in ('2','3','4')):continue
    if inside.contains(g) and not obstacle.intersects(g) and not any(g.intersects(h) for h in placed):best=dist,rot,x,y,g;break
  assert best,r
  _,rot,x,y,g=best;t.SetTextAngle(k.EDA_ANGLE(rot,k.DEGREES_T));t.SetPosition(pt(x,y));b.Add(t);placed.append(g.buffer(.2));print(r,round(x,3),round(y,3),rot)
if __name__=='__main__':
 b=k.LoadBoard(str(BOARD));apply(b);k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(BOARD),b,True)
