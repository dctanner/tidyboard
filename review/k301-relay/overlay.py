"""Model-only review overlay; retain all fixed baseline native model occurrences + poses; replace only K301.
Use with private reference assembled.kicad_pcb from 6556828, verified separately.
"""
from pathlib import Path
import pcbnew as k,sys,json,hashlib
base,board,source,out=map(Path,sys.argv[1:]);bb=k.LoadBoard(str(base));b=k.LoadBoard(str(board));prior={f.GetReference():f for f in bb.GetFootprints()};assert set(prior)=={f.GetReference() for f in b.GetFootprints()}; n=0;mcount=0; missing=[]
for f in b.GetFootprints():
 r=f.GetReference(); old=prior[r];models=list(old.Models());
 if r!='K301':
  assert tuple(old.GetPosition())==tuple(f.GetPosition()) and old.GetOrientationDegrees()==f.GetOrientationDegrees() and old.GetLayer()==f.GetLayer();f.Models().clear()
  for m in models:
   if not Path(m.m_Filename).is_file():missing.append([r,m.m_Filename]);
   f.Add3DModel(m)
 else:
  assert len(models)==1; f.Models().clear();m=k.FP_3DMODEL();m.m_Filename=str(source.resolve());f.Add3DModel(m)
 if len(list(f.Models())):n+=1;mcount+=len(list(f.Models()))
assert not missing,missing; k.SaveBoard(str(out),b); print(json.dumps({'native_registered_model_refs':n,'model_occurrences':mcount,'unmoved_nonK301_refs':len(prior)-1,'board':hashlib.sha256(board.read_bytes()).hexdigest(),'source_overlay':hashlib.sha256(base.read_bytes()).hexdigest(),'model_only_output':hashlib.sha256(out.read_bytes()).hexdigest(),'te_step':hashlib.sha256(source.read_bytes()).hexdigest()}))
