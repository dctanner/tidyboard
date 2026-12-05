"""Print SHA256 manifest for the active design and its selected evidence; does not write inputs.
Use git history for the full project-local library and environment, not these hashes alone.
"""
from pathlib import Path
import hashlib
root=Path(__file__).resolve().parents[2]; h=root/'hardware/tidyboard'; m=root/'manufacturing/assembly'; r=root/'review/render-assets';e=h/'checks/consolidated'
paths=set(h.glob('*.kicad_sch'))|set(h.glob('*.kicad_sym'))|{h/n for n in ('tidyboard.kicad_pcb','tidyboard.kicad_pro','tidyboard.kicad_dru','fp-lib-table','sym-lib-table','checks/all-pins.csv','checks/selected/erc.json.gz')}
paths.update(p for d in (e,r/'consolidated',m,root/'manufacturing/viable') for p in d.rglob('*') if p.is_file() and p!=m/'proof.sha256' and '__pycache__' not in p.parts)
paths.update(r.glob('*.py'));paths.update([r/'asset-lock.json',r/'run.sh',root/'manufacturing/si/paths.py',root/'manufacturing/minsize/selected/panel.py',root/'manufacturing/final/reconcile.py']);paths.update(h/'tools'/n for n in ('cam_audit.py','compact_power.py','fit_paths.py','host_fem.py','host_copper.py','process_returns.py','process_cam.py','process_holes.py','pack_mesh.py','pack_loops.py','test_joined_loads.py'))
for p in sorted(paths):print(hashlib.sha256(p.read_bytes()).hexdigest(),' '+str(p.relative_to(root)))
