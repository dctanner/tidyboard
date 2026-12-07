"""Local-only assembly registration; cannot publish prior licensed geometry. Run from repo root."""
from pathlib import Path
import sys,hashlib,os,json,gzip,csv
import pcbnew as k
H=Path('hardware/lowz-select').resolve();P=Path(sys.argv[1]).resolve();W=Path(sys.argv[2]).resolve();assert W.is_relative_to(Path('.git').resolve()) or not W.is_relative_to(Path.cwd());W.mkdir(exist_ok=True,parents=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();p=H/'tidyboard.kicad_pcb';old=k.LoadBoard(str(P/'assembled.kicad_pcb'));new=k.LoadBoard(str(p));m=json.load((P/'assembly.json').open());assert m['board_sha256']=='3c86722b557f1884ef71759fcf28bfdc8a7883137e9f35340b10590256b0212a'; bb={f.GetReference():f for f in old.GetFootprints()};now={};areas={};changed=set('C510 C560 C526 C561 C562 C911 D902 Q101 Q102 Q201 Q202 Q301'.split());assert sha(P/'assembled.kicad_pcb')==m['overlay'] and sha(p)=='24349a6b59d3e1578b27f195ba7f1bd11bf39106ea1cc164cc27186e4ed1d3fd'
for f in new.GetFootprints():
 r=f.GetReference();label=f.GetLayerName(); oldf=bb.get(r);u=bb['C511'] if r=='C562' else f if r in changed-{'C911','D902'} else oldf
 if r not in changed:assert u.GetPosition()==f.GetPosition() and u.GetOrientationDegrees()==f.GetOrientationDegrees() and u.GetLayer()==f.GetLayer() and u.GetFPIDAsString()==f.GetFPIDAsString()
 models=[]
 for z in u.Models():
  q=Path(z.m_Filename.replace('${KIPRJMOD}',str(H)).replace('${KICAD10_3DMODEL_DIR}','/usr/share/kicad/3dmodels'));assert q.is_file(),q;d=k.FP_3DMODEL();d.m_Filename=str(q);d.m_Offset=z.m_Offset;d.m_Scale=z.m_Scale;d.m_Rotation=z.m_Rotation;models.append(d)
 f.Models().clear()
 for d in models:f.Models().push_back(d)
 if models and r not in changed:assert sha(Path(models[0].m_Filename))==m['items'][r]['sha256'],r
 if models:now[r]=dict(xy=[f.GetPosition().x/1e6,f.GetPosition().y/1e6],a=f.GetOrientationDegrees(),bottom=f.IsFlipped(),model_sha256=sha(Path(models[0].m_Filename)))
 if r in changed:areas[r]=[0 if not oldf else oldf.GetCourtyard(oldf.GetLayer()).Area()/1e12,f.GetCourtyard(f.GetLayer()).Area()/1e12]
assert len(now)==257; k.SaveBoard(str(W/'assembled.kicad_pcb'),new);(W/'items.json').write_text(json.dumps(dict(board_sha256=sha(p),changed=sorted(changed),area_mm2=areas,items=now),indent=1))
