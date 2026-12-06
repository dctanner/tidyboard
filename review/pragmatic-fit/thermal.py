"""Copper binding for the thermal experiment, NOT a junction-temperature solver. Use ports.py export on the exact final native."""
import json,gzip,math,sys
from shapely.geometry import Point,Polygon
import shapely as sh
from pathlib import Path
j=json.load(gzip.open(sys.argv[1]));px=j['pins']['U635.17'][2][0];py=sum(j['pins']['U635.'+str(i)][2][1] for i in (17,18,19,20))/4;win=Point(px,py).buffer(5,quad_segs=128);out={}
for key,rings in j['planes'].items():
 if not key.startswith(('GND:','HOST5_REG:','BUCK_VIN:')):continue
 shapes=[]
 for outer,*hole in rings:
  if len(outer)<3:continue
  s=Polygon(outer,[p for p in hole if len(p)>2]);
  if not s.is_valid:s=sh.make_valid(s)
  if s.intersects(win):shapes.append(s.intersection(win))
 out[key]=sh.union_all(shapes,grid_size=.001).area
holes=[v for v in j['vias'] if v[0]=='GND' and math.dist(v[1],[px,py])<=5];res={'native':j['sha256'],'center_mm':[px,py],'gnd_barrels_within_R5':len(holes),'within_R5_area_mm2':out,'GND_barrels_in_EP':8,'EP_bore_mm':.25,'wall_mm':.018,'EP_axial_only_thermal_K_W':1.6/(.39*8*math.pi*.018*(.25+.018))};Path(sys.argv[2]).write_text(json.dumps(res,indent=1)+'\n')
