"""Explicit host margin ECO: recover lost spreading at the west edge of the regulated
+5V inner-3 CM5 host feeder. Neither switched output, switch path, terminal, keepout,
hole, stack nor reference GND foil changed. Evaluate changes in CAM and DC models.
"""
import sys,json,hashlib
from pathlib import Path
import pcbnew as k
p=Path(sys.argv[1]);b=k.LoadBoard(str(p));src=hashlib.sha256(p.read_bytes()).hexdigest();assert src=='e3333f2c8eabbab71fd5b42eb5067a9a6de6ed4590333b410428251abb696f7e';z,=[z for z in b.Zones() if z.m_Uuid.AsString()=='81b29ac2-3026-4d47-8730-1d1778ae8c8d'];assert z.GetNetname()=='+5V' and list(z.GetLayerSet().Seq())==[k.In3_Cu];o=z.Outline();assert o.FullPointCount()==4
old=[tuple(o.CVertex(j))for j in range(4)];assert old[0][0]<102e6 and old[1][0]<101e6
for j,(x,y) in enumerate(old):
 # West lane formerly clipped/necked. Leave at least 0.65 mm to actual west edge.
 xx=97550000 if x<102e6 else x; yy=100650000 if y<102e6 else y;o.SetVertex(j,k.VECTOR2I(xx,yy))
k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b);print(json.dumps(dict(src=src,result=hashlib.sha256(p.read_bytes()).hexdigest(),zone=z.m_Uuid.AsString(),old_nm=old,new_nm=[tuple(o.CVertex(j)) for j in range(4)])))
