"""Register the existing filled/capped-via process on deliberately routed
same-net coil dogbone-in-land sites revealed by the actual films. Never blanket
all drills; refuse any mismatch not on the relocated R301/D301 supply/coil.
"""
import sys,json,pcbnew as k
from pathlib import Path
B,R=map(Path,sys.argv[1:]);b=k.LoadBoard(str(B.resolve()));vias={v.m_Uuid.AsString():v for v in b.GetTracks() if isinstance(v,k.PCB_VIA)};j=json.loads(R.read_bytes());
for row in j['mismatches']:
 v=vias[row['id']];assert row['in_plotted_land'] and not row['capped'] and not row['filled'] and v.GetNetname() in ('/battery/COIL','/battery/ADAPTER');v.SetCappingMode(k.CAPPING_MODE_CAPPED);v.SetFillingMode(k.FILLING_MODE_FILLED)
k.SaveBoard(str(B.resolve()),b)
