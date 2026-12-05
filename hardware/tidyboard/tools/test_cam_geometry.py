"""Regression: strokes are swept apertures, not bboxes, including rotated Argo lands."""
import math
from gerbonara.graphic_primitives import Rectangle,Arc
from cam_audit import shape,Point
p=shape(Rectangle(0,0,2,.4,math.pi/4));assert abs(p.area-.8)<1e-9 and p.covers(Point(.55,.55)) and not p.covers(Point(.55,-.55))
a=shape(Arc(1,0,0,1,0,0,False,.2));assert a.covers(Point(1.05,0)) and a.covers(Point(0,1.05)) and a.covers(Point(.7071,.7071)) and not a.covers(Point(-1,0));assert abs(a.area-(math.pi*.01+math.pi/2*.2))<.0005
print('PASS rotated macro aperture area/orientation, circular-stroke centerline, end caps, sweep direction and area.')
