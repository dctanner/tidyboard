"""Native extracted copper/keepout geometry, preserving existing routes and non-return supply fills."""
import pcbnew as k,numpy as np,shapely as s
from pathlib import Path
from design import *
ls=[0,4,6,8,10,2];xy=lambda v:(v.x/1e6,v.y/1e6);vec=lambda p:k.VECTOR2I(*[int(round(t*1e6)) for t in p]);bbox=lambda g:(g.GetLeft()/1e6,g.GetTop()/1e6,g.GetRight()/1e6,g.GetBottom()/1e6)
def polys(p,holes=True):
 for i in range(p.OutlineCount()):
  def ring(o):return [xy(o.CPoint(j)) for j in range(o.PointCount())]
  o=p.COutline(i)
  if o.PointCount()>=3:
   poly=s.Polygon(ring(o),[ring(p.CHole(i,j)) for j in range(p.HoleCount(i))] if holes else []);yield s.make_valid(poly) if not poly.is_valid else poly

def copper(b,region,mutable=False):
 obs={l:[] for l in ls}; obs['drill']=[]
 def add(l,g,n):
  if region.intersects(g):obs[l].append((g,n))
 for t in b.GetTracks():
  if not region.intersects(s.box(*bbox(t.GetBoundingBox()))):continue
  n=t.GetNetname();p,q=xy(t.GetStart()),xy(t.GetEnd());
  if isinstance(t,k.PCB_VIA):
   g=s.Point(p).buffer(t.GetWidth(0)/2e6);[add(l,g,n) for l in ls];add('drill',s.Point(p).buffer(t.GetDrillValue()/2e6),'')
  elif isinstance(t,k.PCB_ARC):
   pp=k.SHAPE_POLY_SET();t.TransformShapeToPolygon(pp,t.GetLayer(),0,3000,k.ERROR_OUTSIDE);[add(t.GetLayer(),g,n) for g in polys(pp)]
  else:add(t.GetLayer(),s.LineString([p,q]).buffer(t.GetWidth()/2e6),n)
 for f in b.GetFootprints():
  for p in f.Pads():
   if not region.intersects(s.box(*bbox(p.GetBoundingBox()))):continue
   for l in ls:
    if p.IsOnLayer(l):
     for g in polys(p.GetEffectivePolygon(l)):add(l,g,p.GetNetname())
   d=p.GetDrillSize();
   if d.x:add('drill',s.Point(xy(p.GetPosition())).buffer(max(d.x,d.y)/2e6),'')
 for z in b.Zones():
  if not region.intersects(s.box(*bbox(z.GetBoundingBox()))):continue
  for l in ls:
   if not z.IsOnLayer(l):continue
   if z.GetIsRuleArea():
    for g in polys(z.Outline()):add(l,g,'!')
   elif z.GetNetname() not in ('GND','+3V3'):
    for g in polys(z.GetFilledPolysList(l)):add(l,g,('FILL:' if mutable else '')+z.GetNetname())
 return obs
