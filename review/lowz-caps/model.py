"""Original dimensioned illustration, not a resized manufacturer/stock STEP.
Run: build123d Python model.py DEST.step. RYHT25V1000UF10*12, C48970514
manufacturer size table/D=10, L=12, P=5, d=.6. Seated body, process-trimmed
leads 2.60 mm from component seat (~1.0 mm beyond opposite face)."""
import sys
from build123d import Cylinder, Box, Compound, Pos, Color, export_step
parts=[]
def put(s, pos, name, color):
    s=Pos(*pos)*s;s.label=name;s.color=Color(*color);parts.append(s)
metal=(.78,.79,.77); rubber=(.11,.1,.1); ink=(.18,.21,.4)
put(Cylinder(4.76,.40),(2.5,0,.20),'Sealing rubber',rubber)
put(Cylinder(5,11.45),(2.5,0,6.075),'Aluminium can',metal)
put(Cylinder(4.9,.20),(2.5,0,11.90),'Aluminium top',metal)
# Printing is illustrative, not extra height above the nominal envelope.
put(Box(1.40,4.20,.006),(5.5,0,11.997),'Top cathode mark',ink)
for x in (0,5):put(Cylinder(.30,2.95),(x,0,-1.125),'P%d trimmed lead'%(1 if x==0 else 2),metal)
f=Compound(children=parts);f.label='RYHT25V1000UF10x12 drawing nominal assembly';export_step(f,sys.argv[1]);print(f.bounding_box())
