#!/usr/bin/env python3
"""No design writes. Candidate cross-check against exact parent (two CLI args).
Negative controls ensure a protected corner blocks a chamfer; reject a non-
orthogonal starting profile instead of silently fitting a too-small rectangle.
"""
from pathlib import Path
import json,sys
from shapely import box,union_all,Polygon
from shapely.affinity import rotate,translate
import pcbnew as k
from minimize import boardpoly,constraints,in_outline_frame

def test(old,new):
 source=k.LoadBoard(str(old));dest=k.LoadBoard(str(new));b=boardpoly(source);expected=boardpoly(dest);safe,stats=constraints(source,b);_,baseline=in_outline_frame(b,safe,True);assert baseline.symmetric_difference(expected).area<.25;assert safe.difference(expected).area<1e-6
 # Apply the same real occupied envelopes in transformed frames; witness is
 # checked back against ORIGINAL obligations, not a newly shifted test fixture.
 for deg in (0,90,180,270,23):
  def move(g):return translate(rotate(g,deg,origin=(0,0)),17.25,93.5)
  def back(g):return rotate(translate(g,-17.25,-93.5),-deg,origin=(0,0))
  _,p=in_outline_frame(move(b),move(safe),True);res=back(p);assert safe.difference(res).area<1e-6,(deg,'collision');assert res.area<=b.area-130,(deg,res.area);assert res.buffer(-3).geom_type=='Polygon'
 # Corner interference and unsupported oblique edit rejection.
 b=box(0,0,20,20);g=union_all([box(0,0,2,2),box(2,7,18,13),box(9,0,11,20)]);_,p=in_outline_frame(b,g,True);assert g.difference(p).area<1e-10 and p.contains(box(.002,.002,1.99,1.99));p0=Polygon([(0,0),(20,0),(20,20),(4,20),(0,10)]);
 try:in_outline_frame(p0,g,True)
 except AssertionError:pass
 else:raise AssertionError('unsupported sloped input was accepted')
 print(json.dumps(dict(passed=True,frames_deg=[0,90,180,270,23],area_mm2=expected.area,protected_items=stats,nonorthogonal_rejection='pass',corner_collision='pass'),indent=2))
if __name__=='__main__':test(*(Path(x).resolve() for x in sys.argv[1:]))
