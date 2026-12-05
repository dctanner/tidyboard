"""TI RPW0010A land pattern following 4225183/A, board + stencil pages."""
from design import root
p=root/'GuardParts.pretty';p.mkdir(exist_ok=True)
def pad(i,x,y,w,h,layers='"F.Cu" "F.Mask" "F.Paste"'):
    return f'(pad "{i}" smd roundrect (at {x} {y})(size {w} {h})(roundrect_rratio 0.15)(layers {layers}))'
ls=[]
for sx,k in [(-1,[1,2,3,4]),(1,[10,9,8,7])]:
    for j,y in enumerate([-.7,-.225,.225,.7]):
        ls.append(pad(k[j],sx*.9,y,.6,.30 if j in [0,3] else .25))
        if j in [0,3]:ls.append(pad(k[j],sx*.725,(-1 if j==0 else 1)*.875,.25,.65,'"F.Cu" "F.Mask"'));ls.append(pad('',sx*.725,(-1 if j==0 else 1)*1.025,.25,.35,'"F.Paste"'))
for i,x in [(5,-.25),(6,.25)]:ls.append(pad(i,x,0,.3,2.4,'"F.Cu" "F.Mask"'));ls.append(pad('',x,0,.27,2.2,'"F.Paste"'))
(p/'RPW0010A.kicad_mod').write_text('(footprint "RPW0010A"(version 20241229)(generator pcbnew)(layer "F.Cu")(attr smd)(property "Reference" "REF**"(at 0 -2)(layer "F.SilkS")(effects(font(size 1 1)(thickness .15))))(property "Value" "RPW0010A"(at 0 2)(layer "F.Fab")(effects(font(size 1 1)(thickness .15))))(fp_rect(start -1  -1)(end 1 1)(stroke(width .1)(type default))(fill none)(layer "F.Fab"))(fp_rect(start -1.45 -1.45)(end 1.45 1.45)(stroke(width .05)(type default))(fill none)(layer "F.CrtYd"))(fp_circle(center -1.48 -1.33)(end -1.40 -1.33)(stroke(width .12)(type default))(fill solid)(layer "F.SilkS"))\n'+'\n'.join(ls)+')\n')
