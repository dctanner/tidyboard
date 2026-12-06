"""Two independent refill passes in a disposable mirrored project. Compare actual plotted copper geometry bodies (ignore creation timestamps and plot identity)."""
from pathlib import Path
import shutil,subprocess,sys,json,hashlib,re
D=Path(__file__).resolve().parent;R=D.parents[1];variant=sys.argv[2] if len(sys.argv)>2 else 'mobile7-candidate';assert variant in ('mobile7-candidate','mobile7-local');src=R/'hardware'/variant;W=Path(sys.argv[1]);assert not W.exists();W.mkdir(parents=True);H=W/'hardware';H.mkdir();dest=H/src.name;shutil.copytree(src,dest)
for p in src.parent.iterdir():
 if p!=src:(H/p.name).symlink_to(p.resolve(),target_is_directory=p.is_dir())
b=dest/'tidyboard.kicad_pcb';out={};sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for which in ('saved','refill1','refill2'):
 if which!='saved':subprocess.run(['kicad-cli','pcb','drc','--refill-zones','--save-board','--severity-all','--schematic-parity','--format','json','-o',str(W/(which+'.json')),str(b)],check=True)
 films=W/which;subprocess.run(['kicad-cli','pcb','export','gerbers','-l','F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu','-o',str(films),str(b)],check=True);out[which]={}
 for p in films.iterdir():
  if p.suffix not in ('.gtl','.g1','.g2','.g3','.g4','.gbl'):continue
  data='\n'.join(l for l in p.read_text().splitlines() if not l.startswith(('%TF.CreationDate,','G04 Created by KiCad')));out[which][p.suffix]=hashlib.sha256(data.encode()).hexdigest()
assert all(len(s)==6 for s in out.values());result={'source_sha256':sha(src/'tidyboard.kicad_pcb'),'normalized_copper':out,'saved_equals_refill1':out['saved']==out['refill1'],'refill1_equals_refill2':out['refill1']==out['refill2']};(W/'convergence.json').write_text(json.dumps(result,indent=1)+'\n');print(result)
