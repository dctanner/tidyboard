"""Postprocess the specific R7 routing session, then refill native KiCad zones.
The router-generated VREF dogleg at U101 misses the 0.20-mm clearance by 1 µm.
Move its two joined vertices 18 µm outward (do not relax or exclude the rule).
"""
from pathlib import Path
import pcbnew as p
f=Path(__file__).resolve().parents[1]/'battery.kicad_pcb';b=p.LoadBoard(str(f));moved=0
for t in b.GetTracks():
    if t.GetNetname()!='/VREF' or t.GetLayer()!=p.F_Cu:continue
    for getter,setter in [(t.GetStart,t.SetStart),(t.GetEnd,t.SetEnd)]:
        pt=getter()
        if pt.y==p.FromMM(92.0135):setter(p.VECTOR2I(pt.x,pt.y-p.FromMM(.018)));moved+=1
assert moved==4, f'Expected four joined VREF endpoints in original R7; got {moved}. Already applied or different session?'
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(f),b)
