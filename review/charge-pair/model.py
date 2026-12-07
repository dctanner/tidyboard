"""Public nominal seating-plane model of drawing 63919, not a supplier STEP.
CAD +Y = PCB north; physical pin 1 left/north, gate 4 left/south. Nominal
3.30 square x .75, A1 taken as .025, A3=.20 ref, EP D1=2.25, E1=1.70,
K1=.41 to drain side. Pin-1 marking indicative. Pad tip radii simplified.
"""
import sys
from OCP.gp import gp_Pnt,gp_Ax2,gp_Dir
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox as Box,BRepPrimAPI_MakeCylinder as Cyl
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut as Cut,BRepAlgoAPI_Fuse as Fuse
from OCP.STEPControl import STEPControl_Writer,STEPControl_AsIs
box=lambda x,y,z,w,h,d:Box(gp_Pnt(x,y,z),w,h,d).Shape()
body=box(-1.65,-1.65,.025,3.30,3.30,.725);body=Cut(body,Cyl(gp_Ax2(gp_Pnt(-1.30,1.18,.73),gp_Dir(0,0,1)),.14,.03).Shape()).Shape();ep=box(-.46,-1.125,0,1.70,2.25,.20);term=[]
for y in (.975,.325,-.325,-.975):
 ep=Fuse(ep,box(1.22,y-.15,0,.43,.30,.20)).Shape();term.append(box(-1.65,y-.15,0,.43,.30,.20))
for a in [ep,*term]:body=Cut(body,a).Shape()
w=STEPControl_Writer()
for a in [body,ep,*term]:w.Transfer(a,STEPControl_AsIs)
assert int(w.Write(sys.argv[1]))==1
