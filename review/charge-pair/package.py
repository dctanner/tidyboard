"""Create actual KiCad landing from Vishay AN826 doc 72597, board top view.
Body in this orientation: physical pin 1 at (-X,-Y); 4 (-X,+Y) gate,
8 (+X,-Y) drain. EP and protruding drain toes share copper and mask.
Design stencil (not a Vishay spec); four divided EP windows, distinct toes.
"""
from pathlib import Path
import sys
name='PowerPAK_1212_8S_GDS'
lib=Path(sys.argv[1]);p=[f'(footprint "{name}" (version 20260101) (generator pcbnew) (layer "F.Cu") (attr smd)',
 '(descr "Vishay SiSS76LDN 77631; case 63919; AN826 72597. Alias physical 4:G/1,5-8+EP:D/2,1-3:S/3.")',
 '(property "Reference" "REF**" (at 0 -2.6) (layer "F.SilkS") (effects (font (size .8 .8) (thickness .12))))',f'(property "Value" "{name}" (at 0 2.6) (layer "F.Fab") (effects (font (size .8 .8) (thickness .12))))']
def line(a,b,layer,width):p.append(f'(fp_line (start {a}) (end {b}) (stroke (width {width}) (type solid)) (layer "{layer}"))')
for sz,layer,w in [(1.65,'F.Fab',.05),(2.20,'F.CrtYd',.05)]:
 y=1.95 if layer=='F.CrtYd' else sz
 p.append(f'(fp_rect (start {-sz} {-y}) (end {sz} {y}) (stroke (width {w}) (type solid)) (fill none) (layer "{layer}"))')
line('-1.65 -1.15','-1.15 -1.65','F.Fab',.08);line('-1.73 -1.60','-1.15 -1.60','F.SilkS',.14);line('-1.15 -1.60','-.8 -1.60','F.SilkS',.14)
def pad(n,x,y,w,h,layers):p.append(f'(pad "{n}" smd rect (at {x:.5f} {y:.5f}) (size {w} {h}) (layers {layers}))')
for i,y in enumerate([-.99,-.33,.33,.99]):
 pad('1' if i==3 else '3',-1.435,y,.990,.405,'"F.Cu" "F.Mask" "F.Paste"');pad('2',1.55,y,.760,.405,'"F.Cu" "F.Mask"');pad('',1.69,y,.40,.32,'"F.Paste"')
pad('2',.5575,0,1.725,2.235,'"F.Cu" "F.Mask"')
for x in (.14,.975):
 for y in (-.54,.54):pad('',x,y,.72,.94,'"F.Paste"')
p.extend(['(model "${KIPRJMOD}/mechanical/SiSS76LDN.step" (offset (xyz 0 0 .075)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))',')']);(lib/(name+'.kicad_mod')).write_text('\n'.join(p)+'\n')
