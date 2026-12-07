"""Print AA occupancy of both faces (courtyard plus inherited fitted bodies)."""
import pcbnew as k, shapely as s, numpy as np,csv,sys
from pathlib import Path
b=k.LoadBoard('hardware/lowz-select/tidyboard.kicad_pcb');F={f.GetReference():f for f in b.GetFootprints()};uv=lambda p:tuple(v/1e6 for v in p)
def rings(g):
 for i in range(g.OutlineCount()):
  o=g.COutline(i);yield s.Polygon([uv(o.CPoint(j)) for j in range(o.PointCount())])
boxes={0:[],2:[]}
for f in F.values():
 for layer,side in [(k.F_CrtYd,0),(k.B_CrtYd,2)]:
  boxes[side].extend((g,f.GetReference()) for g in rings(f.GetCourtyard(layer)))
for r in csv.DictReader(open('review/lowz-select/evidence/bodies.csv')):
 boxes[{'F':0,'B':2}[r['side']]].append((s.box(float(r['x_min']),-float(r['y_max_STEP']),float(r['x_max']),-float(r['y_min_STEP'])),r['ref']))
for z in b.Zones():
 if z.GetIsRuleArea() and ('Panasonic' in z.GetZoneName() or 'C911' in z.GetZoneName()):
  for l in [0,2]:
   if z.IsOnLayer(l):boxes[l].extend((g,z.GetZoneName().split()[0]) for g in rings(z.Outline()))
if __name__=='__main__':
 for side in [0,2]:
  print('side',side);gs=[g for g,r in boxes[side]];tree=s.STRtree(gs);print('        '+'         '.join(str(x) for x in range(100,190,10)));
  for y in range(100,194):
   out='';
   for x in range(97,187):
    ids=tree.query(s.box(x-.4,y-.4,x+.4,y+.4),predicate='intersects'); out+=('.' if not len(ids) else boxes[side][ids[0]][1][0]);
   print(y,out)
