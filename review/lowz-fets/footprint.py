"""Original TI Q5B lands, SLPS488B pp 8–9; rotate printed land drawing 180 degrees for top-view pin 1 NW. GDS aliases are schematic terminal numbers, NOT physical pin numbers."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/'TidyJoined.pretty'/'TI_Q5B_GDS.kicad_mod'
a=['(footprint "TI_Q5B_GDS" (version 20260101) (generator "lowz") (layer "F.Cu")','(descr "TI SLPS488B p9, GDS aliases: physical 4=1/G, 5..8+EP=2/D, 1..3=3/S; terminal 1 at NW.")','(attr smd)','(property "Reference" "REF**" (at 0 -3.5) (layer "F.SilkS") (effects (font (size .8 .8) (thickness .12))))','(property "Value" "TI_Q5B_GDS" (at 0 3.5) (layer "F.Fab") (effects (font (size .8 .8) (thickness .12))))']
def rect(x,y,w,h,ly):a.append(f'(fp_rect (start {x} {y}) (end {x+w} {y+h}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.{ly}"))')
def pad(n,x,y,w,h,ls):a.append(f'(pad "{n}" smd rect (at {x:.6f} {y:.6f}) (size {w:.6f} {h:.6f}) (layers '+ ' '.join('"F.'+l+'"' for l in ls.split())+'))')
rect(-3,-2.5,6,5,'Fab');rect(-3.71,-2.8,7.42,5.6,'CrtYd');a.append('(fp_circle (center -3.25 -2.65) (end -3.13 -2.65) (stroke (width .12) (type solid)) (fill solid) (layer "F.SilkS"))');
# One uninterrupted notched D paddle; no internal mask slivers or paste on joins.
pad('2',.941,0,3.850,4.520,'Cu Mask')
for i,y in enumerate((-1.905,-.635,.635,1.905)):
 pad('1' if i==3 else '3',-2.770,y,1.372,.710,'Cu Mask');pad('2',3.156,y,.600,.710,'Cu Mask');pad('',-2.757,y,1.072,.562,'Paste');pad('',2.910,y,.766,.508,'Paste')
# Stencil: .300 web between rows, .350 between columns, .286 to fingers.
for x in (-.050,1.594):
 for y in (-1.569,-.523,.523,1.569):pad('',x,y,1.294,.746,'Paste')
a.extend(['(model "${KIPRJMOD}/mechanical/TI-Q5B.step" (offset (xyz 0 0 0.075)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))',')']);p.write_text('\n'.join(a)+'\n')
