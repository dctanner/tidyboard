"""Private only: exact registered incumbent assembly, same location/pose per reference. Worst-case reciprocal review fits R1000 too."""
import sys,json,os,hashlib,pcbnew as k
from pathlib import Path
from design import *
H=Path(project); old=Path(sys.argv[1]);W=Path(sys.argv[2]);W.mkdir(exist_ok=True,parents=True); h=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();base=k.LoadBoard(str(old/'assembled.kicad_pcb'));b=k.LoadBoard(str(H/'tidyboard.kicad_pcb'));B={f.GetReference():f for f in base.GetFootprints()};fit={};notes={}
for f in b.GetFootprints():
 r=f.GetReference();orig=B.get(r,f);assert r in parts or (orig.GetPosition()==f.GetPosition() and orig.GetLayer()==f.GetLayer() and orig.GetOrientationDegrees()==f.GetOrientationDegrees());mods=[]
 for model in orig.Models():
  v=k.FP_3DMODEL();v.m_Filename=model.m_Filename.replace('${KICAD10_3DMODEL_DIR}','/usr/share/kicad/3dmodels');v.m_Offset=model.m_Offset;v.m_Rotation=model.m_Rotation;v.m_Scale=model.m_Scale
  if not Path(v.m_Filename).exists():
   if r=='U1002':v.m_Filename=v.m_Filename.replace('EP1.23x1.23mm','EP1.6x1.6mm');notes[r]='KiCad analog 3x3 TQFN, same body and pitch, not exact EP; NOT land authority.'
   elif r=='U1000':v.m_Filename=str(W/'DYY-envelope.step');notes[r]='Conservative simple 3.5 x 4.4 x 1.2 mm external package allowance, not a vendor model.'
  assert Path(v.m_Filename).is_file(),(r,v.m_Filename);mods.append(v)
 f.Models().clear()
 for v in mods:f.Models().push_back(v)
 if mods:fit[r]=dict(xy=[f.GetPosition().x/1e6,f.GetPosition().y/1e6],a=f.GetOrientationDegrees(),bottom=f.IsFlipped(),model_sha256=h(Path(mods[0].m_Filename)))
 if r=='R1000':f.SetDNP(False)
assert len(fit)==257+len(parts);k.SaveBoard(str(W/'assembled.kicad_pcb'),b);(W/'items.json').write_text(json.dumps(dict(board_sha256=h(H/'tidyboard.kicad_pcb'),changed=list(parts),area_mm2={},items=fit,notes=notes),indent=1))
