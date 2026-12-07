"""Make a private normalized assembled overlay from the pinned exact compact-bias occurrence set, not a naked PCB export. Do not redistribute component vendor assets."""
from pathlib import Path
import sys,hashlib,json,pcbnew as k
D=Path(__file__).resolve().parent;R=D.parents[1];H=R/'hardware/lowz-fets';W=Path(sys.argv[1]).resolve();assert not W.is_relative_to(R);W.mkdir(parents=True,exist_ok=True);baseline=Path('/var/tmp/hybrid-selection-dz12OC/promoted/fit1');data=json.loads((baseline/'assembly.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert sha(baseline/'assembled.kicad_pcb')==data['overlay'] and data['board_sha256']=='3c86722b557f1884ef71759fcf28bfdc8a7883137e9f35340b10590256b0212a';a=k.LoadBoard(str(baseline/'assembled.kicad_pcb'));p=H/'tidyboard.kicad_pcb';b=k.LoadBoard(str(p));orig={f.GetReference():f for f in a.GetFootprints()};refs=set(json.loads((D/'poses.json').read_text()));items=data['items'];
for f in b.GetFootprints():
 r=f.GetReference();before=orig[r];assert f.m_Uuid==before.m_Uuid
 if r in refs:
  mods=list(f.Models());assert len(mods)==1;q=mods[0];absfile=H/q.m_Filename.removeprefix('${KIPRJMOD}/');q.m_Filename=str(absfile);items[r]={'asset':absfile.name,'sha256':sha(absfile),'xy':[x/1e6 for x in f.GetPosition()],'rot':f.GetOrientationDegrees(),'side':f.GetLayerName(),'basis':'original dimensioned TI Q5B + 75 um nominal standoff'}
 else:
  assert before.GetFPIDAsString()==f.GetFPIDAsString() and f.GetOrientationDegrees()==before.GetOrientationDegrees() and f.GetLayer()==before.GetLayer() and f.GetPosition()==before.GetPosition();mods=list(before.Models());
  for q in mods:
   if r in items:assert sha(Path(q.m_Filename))==items[r]['sha256']
 # Create copied SWIG model descriptors before clearing storage.
 chosen=[]
 for v in mods:
  z=k.FP_3DMODEL();z.m_Filename=v.m_Filename;z.m_Offset=v.m_Offset;z.m_Scale=v.m_Scale;z.m_Rotation=v.m_Rotation;chosen.append(z)
 f.Models().clear()
 for v in chosen:f.Models().push_back(v)
ov=W/'assembled.kicad_pcb';assert k.SaveBoard(str(ov),b);(W/'assembly.json').write_text(json.dumps(dict(items=items,board_sha256=sha(p),overlay=sha(ov),before=data['board_sha256'],delta=sorted(refs)),indent=1)+'\n')
