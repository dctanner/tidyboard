"""Remove only new copper confirmed dangling by native DRC; no changes permitted to inherited objects, zones, pads or rules."""
import os,sys,json,subprocess
from geometry import *
A=Path(project);W=Path(os.environ['TMPDIR']).parent;filename=A/'tidyboard.kicad_pcb';base=k.LoadBoard('hardware/lowz-select/tidyboard.kicad_pcb');old={t.m_Uuid.AsString() for t in base.GetTracks()};trim=[]
for i in range(24):
 out=W/f'prune{i}.json';subprocess.run(['kicad-cli','pcb','drc','--schematic-parity','--format','json','-o',out,filename],check=True);D=json.load(open(out));assert not D['unconnected_items'] and not D['schematic_parity'];vv=D['violations'];
 if not vv:break
 assert all(v['type'] in ('track_dangling','via_dangling') for v in vv),vv;ids={z['uuid'] for v in vv for z in v['items']};assert not old&ids;b=k.LoadBoard(str(filename));records=list(b.GetTracks());
 for t in records:
  if t.m_Uuid.AsString() not in ids:continue
  gp=t.GetParentGroup();gp.RemoveItem(t) if gp else None;trim.append((t.GetNetname(),t.m_Uuid.AsString()));b.Remove(t)
 k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(filename),b)
else:raise RuntimeError('pruning did not converge')
print('zero error, zero open, zero parity after trimming',len(trim));json.dump(trim,open(W/'trimmed.json','w'))
