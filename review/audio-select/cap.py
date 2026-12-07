"""Commit Type VII fill/cap design intent to exactly those *new* through vias registered inside actual plotted surface lands."""
from geometry import *
import sys,json,hashlib
A=Path(project);pcb=A/'tidyboard.kicad_pcb';q=json.load(open(sys.argv[1]));assert q['board_sha256']==hashlib.sha256(pcb.read_bytes()).hexdigest();b=k.LoadBoard(str(pcb));base=k.LoadBoard('hardware/lowz-select/tidyboard.kicad_pcb');old={t.m_Uuid.AsString() for t in base.GetTracks()};T={t.m_Uuid.AsString():t for t in b.GetTracks() if isinstance(t,k.PCB_VIA)}
for z in q['mismatches']:
 assert z['id'] not in old and z['in_plotted_land'] and not z['filled'] and not z['capped'];t=T[z['id']];t.SetFillingMode(k.FILLING_MODE_FILLED);t.SetCappingMode(k.CAPPING_MODE_CAPPED)
print('registered new in-land Type VII via specification',len(q['mismatches']));k.SaveBoard(str(pcb),b)
