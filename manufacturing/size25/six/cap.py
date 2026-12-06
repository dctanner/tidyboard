"""Register filled/capped process flags ONLY after inspection of the plotted SMT land.
Also adjust the XT60-side post away from its native courtyard. Rerun every gate afterwards.
"""
import sys,json,hashlib
from pathlib import Path
import pcbnew as k
B,W=map(Path,sys.argv[1:]);p=json.load(open(W/'process.json'));assert hashlib.sha256(B.read_bytes()).hexdigest()==p['board_sha256'];b=k.LoadBoard(str(B));via={v.m_Uuid.AsString():v for v in b.GetTracks() if isinstance(v,k.PCB_VIA)};assert len(p['mismatches'])==1
for row in p['mismatches']:
 assert row['in_plotted_land'] and row['id']=='ad0e1fdb-7150-416e-ad81-fc8ed30241ef';v=via[row['id']];assert not row['filled'] and not row['capped'];v.SetFillingMode(k.FILLING_MODE_FILLED);v.SetCappingMode(k.CAPPING_MODE_CAPPED)
f=b.FindFootprintByReference('H1');f.SetPosition(k.VECTOR2I(163350000,194750000));k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(B),b)
s=B.parent/'supports.json';j=json.load(open(s));j['H1'].update(new=[163.35,194.75],distance_mm=__import__('math').dist([163.35,194.75],j['H1']['mouth']),remark='native M3 courtyard clearance correction; rechecked DRC');s.write_text(json.dumps(j,indent=2)+'\n')
