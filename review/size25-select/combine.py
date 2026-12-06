"""Negative experiment: run the functional cell's guarded slow-net router on the rotated-core eight-layer candidate itself, not by transplanting its tracks. No production authority."""
import hashlib, json, sys
from pathlib import Path
root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root/'manufacturing/size25-eight-functional'))
import build, crossings, maze
src = root/'exploration/eight-core/jlc08161h/tidyboard.kicad_pcb'
assert hashlib.sha256(src.read_bytes()).hexdigest() == '5608ef7b35eeb219de75c3f9b0a71b5f2243fe4815954aba4dde191561374c63'
o = json.loads((src.parent/'evidence/register.json').read_text())['outline']
x,y,X,Y = o['bounds_mm']; assert (x,y,X,Y) == (100,100,182,186)
for mod in (build,maze): mod.X, mod.Y, mod.W, mod.H = x,y,X-x,Y-y
# Core signal foils and sheets retain their true geometry/net. Reference L2/L7 cannot carry new tracks.
dst, receipt = map(Path,sys.argv[1:]); assert dst.resolve()!=src.resolve() and not dst.exists() and not receipt.exists()
# pcbnew.SaveBoard inherits project rules from the LOADED path, not the destination. Stage the source in a scratch exact95 project first or via/clearance defaults silently change.
import shutil
pro = root/'hardware/exact95/tidyboard.kicad_pro'; target_pro=dst.with_suffix('.kicad_pro'); assert target_pro.read_bytes()==pro.read_bytes() and '.git' in dst.parts or (target_pro.read_bytes()==pro.read_bytes() and not dst.resolve().is_relative_to(root))
shutil.copyfile(src,dst); crossings.main(dst,dst,receipt,True); assert json.loads(target_pro.read_text())['board']['design_settings']==json.loads(pro.read_text())['board']['design_settings']
# KiCad 10 pcbnew serializer drops standalone top-level user properties. Restore ONLY the original stack declaration; register.py will independently check every layer and the job.
text=dst.read_text(); tag='\t(property "FabStack" "JLC08161H-3313")\n'; assert src.read_text().count(tag)==1 and text.count(tag)==0 and text.count('\t(layers\n')==1
dst.write_text(text.replace('\t(layers\n',tag+'\t(layers\n',1)); record=json.loads(receipt.read_text()); record['board_sha256']=hashlib.sha256(dst.read_bytes()).hexdigest(); receipt.write_text(json.dumps(record,indent=1)+'\n')
