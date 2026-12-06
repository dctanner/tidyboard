"""Convert an individually acquired public TE customer-view 3D PDF to a real registered faceted STEP.
No cloud CAD, no board file input. Pre-decode PDF's U3D stream to ASCII STL using u3d-to-stl.
TE B1 mesh positions are exact for this source; script deliberately refuses different dimensions.
"""
import sys, pathlib, collections, math, json, itertools
from OCP.gp import gp_Pnt
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon,BRepBuilderAPI_MakeFace,BRepBuilderAPI_Sewing,BRepBuilderAPI_MakeSolid
from OCP.BRep import BRep_Builder,BRep_Tool
from OCP.TopoDS import TopoDS,TopoDS_Compound
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SHELL
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.STEPControl import STEPControl_Writer,STEPControl_AsIs
f,out=map(pathlib.Path,sys.argv[1:3]); verts=[tuple(map(float,line.split()[1:])) for line in f.read_text().splitlines() if 'vertex' in line]; assert len(verts)==3*1391
tr=lambda p:tuple(round(v,6) for v in (-p[0]+.1,-p[1]+.04,p[2]+9.9)); v=[tr(p) for p in verts];bounds=[(min(p[i] for p in v),max(p[i] for p in v)) for i in range(3)]; assert bounds==[(-5.9,6.1),(-6.46,6.54),(-2.8,9.9)]
# Actual five tip silhouettes, not the case centre alone, register the part and prevent accidental mirroring.
tips={1:(-3.22,1.48),2:(4.28,-5.12),3:(3.78,5.08),4:(-4.22,5.08),5:(3.78,2.08)}; tips_meas={}
for n,(x,y) in tips.items():
 a=[p for p in v if p[2]==-2.8 and math.hypot(p[0]-x,p[1]-y)<.8];d=[(min(p[i] for p in a),max(p[i] for p in a)) for i in range(2)]; assert all(abs((lo+hi)/2-c)<1e-5 for (lo,hi),c in zip(d,[x,y]));tips_meas[n]=d
sew=BRepBuilderAPI_Sewing(.00001);degen=0
for a,b,c in zip(v[::3],v[1::3],v[2::3]):
 if len({a,b,c})!=3:degen+=1;continue
 wire=BRepBuilderAPI_MakePolygon(gp_Pnt(*a),gp_Pnt(*b),gp_Pnt(*c),True); sew.Add(BRepBuilderAPI_MakeFace(wire.Wire()).Face())
sew.Perform();sewed=sew.SewedShape();builder=BRep_Builder();comp=TopoDS_Compound();builder.MakeCompound(comp);ex=TopExp_Explorer(sewed,TopAbs_SHELL);items=[]
while ex.More():
 sh=(getattr(TopoDS,'Shell_s',None) or TopoDS.Shell)(ex.Current());isclosed=BRep_Tool.IsClosed_s(sh);solid=BRepBuilderAPI_MakeSolid(sh).Solid() if isclosed else sh; prop=GProp_GProps();BRepGProp.VolumeProperties_s(solid,prop)
 if prop.Mass()<0:solid=solid.Reversed()
 builder.Add(comp,solid);items.append([isclosed,round(abs(prop.Mass()),5),bool(BRepCheck_Analyzer(solid).IsValid())]);ex.Next()
assert items;writer=STEPControl_Writer();writer.Transfer(comp,STEPControl_AsIs);writer.Write(str(out));print(json.dumps({'bounds_mm':bounds,'facets':len(v)//3,'degenerate':degen,'sewing_free_edges':sew.NbFreeEdges(),'components_closed_volume_mm3_valid':items,'five_registered_terminal_tip_bounds_local_mm':tips_meas},indent=1))
