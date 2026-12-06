"""Mark native checkpoint, do not alter constraints or source connectivity."""
import pcbnew as k,json,os
from pathlib import Path
p=Path(os.environ['TMPDIR'])/'project/tidyboard.kicad_pcb';b=k.LoadBoard(str(p));assert b.GetCopperLayerCount()==8;t=b.GetTitleBlock();t.SetTitle('UNVERIFIED PARTIAL ROUTE - DO NOT BUILD');t.SetComment(0,json.loads(Path('exploration/eight-core/stack.json').read_text())['name']);b.SetTitleBlock(t);assert k.SaveBoard(str(p),b)
