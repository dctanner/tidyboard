"""Capture exact offline receipts. argv: CAM-dir power-dir firmware-dir firmware-log. Does NOT authorize a manufacturing package."""
from pathlib import Path
import gzip,tarfile,json,hashlib,sys,shutil,subprocess
D=Path(__file__).resolve().parent;E=D/'evidence';R=D.parents[1];cam,power,fw,log=map(Path,sys.argv[1:]);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();B=R/'hardware/mobileclose-verify/tidyboard.kicad_pcb';reg=json.loads((cam/'register.json').read_bytes());assert reg['board_sha256']==sha(B)
for name in ('saved.json','refill.json','pins.log','film.log'):shutil.copyfile(cam/name,E/name)
for name in ('register.json','erc.json','partitions.json','pins.csv'):(E/(name+'.gz')).write_bytes(gzip.compress((cam/name).read_bytes(),mtime=0))
with tarfile.open(E/'INSPECTION-ONLY-CAM.tgz','w:gz')as f:f.add(cam/'films',arcname='inspection-films')
for p in power.glob('*'):
 if p.name in ('host.gz','path.gz')or p.suffix=='.log':continue
 if '.z' in p.name or p.name.startswith('path.'):shutil.copyfile(p,E/p.name)
 else:(E/(p.name+'.gz')).write_bytes(gzip.compress(p.read_bytes(),mtime=0))
for n in ('plant.json','analog.json'):shutil.copyfile(fw/n,E/n)
with tarfile.open(E/'SPICE-cases.tgz','w:gz')as f:f.add(fw/'spice',arcname='spice')
shutil.copyfile(log,E/'firmware.log');(E/'model.json').write_bytes(subprocess.check_output([sys.executable,'-B',str(D/'model.py'),str(power)]));
receipt={'native':sha(B),'files':{str(p.relative_to(R)):sha(p) for p in sorted((R/'hardware/mobileclose-verify').rglob('*')) if p.is_file() and not p.name.endswith(('.kicad_prl','.kicad_prl-bak','.lck'))},'fw':{p.name:sha(p)for p in sorted((D/'fw').iterdir()) if p.is_file()},'CAM_archive':sha(E/'INSPECTION-ONLY-CAM.tgz'),'fixture_elf':sha(fw/'no-outputs-cycle-test.elf') if (fw/'no-outputs-cycle-test.elf').exists()else None,'inspection_elf':sha(fw/'inspection-only.elf'),'release':False};(E/'receipt.json').write_text(json.dumps(receipt,indent=1)+'\n')
