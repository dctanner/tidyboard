"""Original nominal TI Q5B package solid from SLPS488B p8 (mm); independent dimensional CAD not a supplier STEP. Positive CAD Y is KiCad top-view north. Includes exposed paddle and eight terminals, molded top taper and pin-1 cavity. STEP coordinates at terminal seating plane; footprint sets solder standoff."""
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut,BRepAlgoAPI_Fuse
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.gp import gp_Pnt,gp_Ax2,gp_Dir
from OCP.STEPControl import STEPControl_Writer,STEPControl_AsIs
import sys
box=lambda x,y,z,a,b,c:BRepPrimAPI_MakeBox(gp_Pnt(x,y,z),a,b,c).Shape()
def section(dx,dy,z):
 p=BRepBuilderAPI_MakePolygon()
 for x,y in ((-dx,-dy),(dx,-dy),(dx,dy),(-dx,dy)):p.Add(gp_Pnt(x,y,z))
 p.Close();return p.Wire()
s=BRepOffsetAPI_ThruSections(True,True);s.AddWire(section(3,2.5,.015));s.AddWire(section(3,2.5,.22));s.AddWire(section(2.94,2.46,1));s.Build();body=BRepAlgoAPI_Cut(s.Shape(),BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(-2.20,1.73,.96),gp_Dir(0,0,1)),.23,.1).Shape()).Shape();ep=box(-1.04,-2.11,0,3.58,4.22,.20);term=[]
for y in (1.905,.635,-.635,-1.905):
 ep=BRepAlgoAPI_Fuse(ep,box(2.33,y-.205,0,.67,.41,.20)).Shape();term.append(box(-3,y-.205,0,.56,.41,.20))
wr=STEPControl_Writer()
for t in [ep,*term]:body=BRepAlgoAPI_Cut(body,t).Shape()
for t in [body,ep,*term]:wr.Transfer(t,STEPControl_AsIs)
assert int(wr.Write(sys.argv[1]))==1
