"""Relocate actual connector legends reported in native DRC, never drop/resize them.
Use the mounted-side courtyard in addition to silk, exposed lands and routed edge.
"""
import sys,json,math,hashlib
from pathlib import Path
import pcbnew as k, shapely as s
from shapely.affinity import translate,rotate
B=Path(sys.argv[1]);report=json.load(open(sys.argv[2]));b=k.LoadBoard(str(B));uid=lambda o:o.m_Uuid.AsString();xy=lambda p:tuple(x/1e6 for x in p)
def polys(p):
 for j in range(p.OutlineCount()):
  c=p.COutline(j);coords=[xy(c.CPoint(i)) for i in range(c.PointCount())]
  if len(coords)>2:yield s.Polygon(coords).buffer(0)
def geo(o,l):
 p=k.SHAPE_POLY_SET();o.TransformShapeToPolygon(p,l,0,3000,k.ERROR_OUTSIDE);return s.union_all(list(polys(p)))
texts={uid(e):e for e in b.GetDrawings() if isinstance(e,k.PCB_TEXT)};hits={x['uuid'] for v in report['violations'] if v['type'].startswith('silk_') for x in v['items'] if x['uuid'] in texts};board=k.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(board,False);outline=s.union_all(list(polys(board))).buffer(-.22);moves=[]
for lay,court,cu,mask in [(k.F_SilkS,k.F_CrtYd,k.F_Cu,k.F_Mask),(k.B_SilkS,k.B_CrtYd,k.B_Cu,k.B_Mask)]:
 obstacles=[]
 for f in b.GetFootprints():
  if f.GetReference()!='MODULE1':obstacles.extend(polys(f.GetCourtyard(court)))
  obstacles += [geo(o,lay) for o in f.GraphicalItems() if o.GetLayer()==lay]
  obstacles += [geo(p,cu).buffer(.06) for p in f.Pads() if p.IsOnLayer(mask)]
 for o in b.GetDrawings():
  if o.GetLayer()==lay and uid(o) not in hits:obstacles.append(geo(o,lay))
 for u in sorted(hits,key=lambda u:(len(texts[u].GetText()),u)):
  t=texts[u]
  if t.GetLayer()!=lay:continue
  obs=s.STRtree(obstacles);g=geo(t,lay);orig=xy(t.GetPosition());ans=None
  gs={0:g,90:rotate(g,-90,origin=orig)}
  for dx,dy,ang in sorted([(ix*.50,iy*.50,a)for ix in range(-64,65) for iy in range(-64,65) for a in gs],key=lambda p:p[0]**2+p[1]**2+(4 if p[2] else 0)):
   h=translate(gs[ang],dx,dy)
   if outline.covers(h) and not len(obs.query(h,predicate='dwithin',distance=.155)):
    ans=(dx,dy,ang);break
  assert ans,('no legal site',t.GetText());dx,dy,ang=ans;t.Rotate(t.GetPosition(),k.EDA_ANGLE(ang,k.DEGREES_T));t.Move(k.VECTOR2I(round(dx*1e6),round(dy*1e6)));moves.append([t.GetText(),orig,[dx,dy],ang]);obstacles.append(h)
k.SaveBoard(str(B),b);print(json.dumps(moves));(B.parent/'legend-shifts.json').write_text(json.dumps(moves,indent=2)+'\n')
