"""Regression guard for this compact-lane topology only; not DRC/thermal proof."""
from compact_power import run
from compose import D,k
from compact_placement import outline
import math
import json
p=D/'tidyboard.kicad_pcb';r=run(p);b=k.LoadBoard(str(p));assert r==json.loads((D/'checks/compact-power.json').read_text()) # every measured chain and hash, not just the old compact-lane hash
assert math.isclose(abs(sum(x*Y-X*y for (x,y),(X,Y) in zip(outline,outline[1:]+outline[:1])))/2,15561.665)
for ref in ('U500','Q900','U905'):assert b.FindFootprintByReference(ref).GetLayer()==k.B_Cu
assert b.FindFootprintByReference('J301').IsDNP(); assert b.FindFootprintByReference('J800').GetLayer()==k.F_Cu
for ref,pos in zip(('H1','H2','H3','H4'),((259,204),(161,204),(259,134),(161,134))):assert tuple(v/1e6 for v in b.FindFootprintByReference(ref).GetPosition())==pos
tr={(z['start'],z['end'],z['layer']):z for z in r['trunks']};assert tr['J301','TP900','B.Cu']['length_mm']<13;assert tr['TP901','J800.1','F.Cu']['length_mm']<46;assert tr['TP904','J800.2','B.Cu']['length_mm']<20
assert tr['TP502','@140.7,130','B.Cu']['R80_mohm']+tr['@140.7,130','@140.742,127.881','B.Cu']['R80_mohm']<4
assert {z['land']:z['n'] for z in r['via_fields']}['TP900']==9 and r['steady_pack_A']==8.4707 and r['pulse_pack_A']==9.9565
print('PASS frozen layout, hole array, side/guard choices, measured hot copper chains and low-line envelope. Not bench qualification.')
