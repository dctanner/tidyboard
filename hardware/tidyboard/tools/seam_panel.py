#!/usr/bin/env python3
"""Inspection-only 2-up rectangular blank estimate for an orthogonal board.
Search corner-alignment translations and four rotations; no rails/coupons,
mousebites or fab approval. Material reductions are not prices or yield.
"""
from pathlib import Path
import hashlib,json,sys,itertools,math
import pcbnew as k
from shapely.geometry import Polygon
from shapely.affinity import translate,rotate

def at_zero(p):return translate(p,-p.bounds[0],-p.bounds[1])
def run(fn):
 b=k.LoadBoard(str(fn));q=k.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(q,False);a=at_zero(Polygon([(v.x/1e6,v.y/1e6)for v in q.Outline(0).CPoints()]));best=(math.inf,);tested=0
 for deg in (0,90,180,270):
  c=at_zero(rotate(a,deg));aa=a.buffer(1,join_style='mitre');cc=c.buffer(1,join_style='mitre');ax,ay=zip(*aa.exterior.coords);bx,by=zip(*cc.exterior.coords)
  def shifts(A,B):return sorted(set(round(i-j,6) for i in A for j in B)|{0})
  for x,y in itertools.product(shifts(ax,bx),shifts(ay,by)):
   width=max(a.bounds[2],x+c.bounds[2])-min(x,0);height=max(a.bounds[3],y+c.bounds[3])-min(y,0);score=(round(width*height,6),round(max(width,height),6),deg,x,y,round(width,6),round(height,6));tested+=1
   if score>=best:continue
   moved=translate(cc,x,y)
   if aa.intersection(moved).area>1e-7:continue
   best=score
 area,_,deg,x,y,w,h=best
 return dict(sha256=hashlib.sha256(fn.read_bytes()).hexdigest(),two_up_width_mm=w,two_up_height_mm=h,per_board_blank_mm2=area/2,rotation_deg=deg,offset_mm=[x,y],nominal_board_clearance_mm=a.distance(translate(at_zero(rotate(a,deg)),x,y)),grid_candidates=tested)
if __name__=='__main__':print(json.dumps(dict(study='Restricted two-up candidates, 2 mm nominal router gap, no rails, no fixture or tooling qualification.',baseline=run(Path(sys.argv[1])),packed=run(Path(sys.argv[2]))),indent=2))
