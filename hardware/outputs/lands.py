"""Original lands from package drawings listed in SOURCES.md (top view)."""
from pathlib import Path
from capture import root,q
D=root/'OutputParts.pretty';D.mkdir(exist_ok=True)
def stock(name,pads,x1,y1,x2,y2,th=False):
    text=f'(footprint "{name}" (version 20241229) (generator pcbnew) (layer "F.Cu") (attr {"through_hole" if th else "smd"})\n(property "Reference" "REF**" (at 0 {y1-1} 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15)))) (property "Value" "{name}" (at 0 {y2+1} 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))\n'
    for layer,delta,width in [('F.CrtYd',.25,.05),('F.Fab',0,.1)]:text+=f'(fp_rect (start {x1-delta} {y1-delta}) (end {x2+delta} {y2+delta}) (stroke (width {width}) (type default)) (fill none) (layer "{layer}"))\n'
    text+=f'(fp_circle (center {x1-.25} {y1-.25}) (end {x1-.10} {y1-.25}) (stroke (width 0.15) (type default)) (fill solid) (layer "F.SilkS"))\n'
    (D/(name+'.kicad_mod')).write_text(text+'\n'.join(pads)+')\n')
def sm(i,x,y,w,h,layers='"F.Cu" "F.Paste" "F.Mask"'):return f'(pad "{i}" smd roundrect (at {x} {y}) (size {w} {h}) (roundrect_rratio 0.15) (layers {layers}))'
def make():
    stock('OKR-T10-W12',[f'(pad "{i+1}" thru_hole {"rect" if i==0 else "circle"} (at {(i-2)*1.70} 0) (size 1.42 1.42) (drill 0.95) (layers "*.Cu" "*.Mask"))' for i in range(5)],-5.33,-5.6,5.33,2.54,True)
    pads=[sm(i+1,-2.4,(i-1.5)*.5,.6,.25) for i in range(4)]+[sm(17-i,2.4,(i-1.5)*.5,.6,.25) for i in range(4)]
    for x,a,b,l in [(-2.04,5,21,.65),(-1.54,6,20,.60),(1.54,12,19,.60),(2.04,13,18,.65)]:
        pads.extend([sm(a,x,1.7-l/2,.25,l),sm(b,x,-1.7+l/2,.25,l)])
    for i,x in enumerate([-1.04,-.54,0,.54,1.04]):pads.append(sm(i+7,x,0,.25,3.4))
    pads.append(sm(9,0,0,.33,2.35,'"F.Cu" "F.Mask"'));stock('RYQ0021A',pads,-2.75,-1.75,2.75,1.75)
if __name__=='__main__':make()
