"""Install per-via Type-VII process flags based on fresh, independently registered CAM.
Workflow: preflight plots -> process_holes & process_cam -> this step -> RE-PLOT & check.
U101.25's six plated thermal footprint holes are not route-via objects; traveler governs them.
"""
import json,sys
import pcbnew as k
from keyed_eco import BOARD
b=k.LoadBoard(str(BOARD));vs={v.m_Uuid.AsString():v for v in b.GetTracks() if isinstance(v,k.PCB_VIA)};source=json.load(open(sys.argv[1]));assert not source['issues'];chosen=set();thermal=set()
for r in source['plated_in_land']:
 if r['kind']=='PTH':assert r['drill']=='U101.25';thermal.add(tuple(r['xy']));continue
 assert r['kind']=='via';v=vs[r['drill']];assert v.GetNetname()==r['net'] and [v.GetX()/1e6,-v.GetY()/1e6]==r['xy'];chosen.add(r['drill'])
assert len(thermal)==6 and chosen
for uid,v in vs.items():
 v.SetFillingMode(k.FILLING_MODE_FILLED if uid in chosen else k.FILLING_MODE_FROM_BOARD);v.SetCappingMode(k.CAPPING_MODE_CAPPED if uid in chosen else k.CAPPING_MODE_FROM_BOARD)
assert k.SaveBoard(str(BOARD),b,True);print(f'{len(chosen)} native plated-over filled vias; {len(thermal)} separate thermal-pad holes per traveler')
