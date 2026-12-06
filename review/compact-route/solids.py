"""Use the pinned harness body recipe on an independently re-exported candidate
assembly. Rebind the **asset** selector only, checking canonical pad geometry,
source model digests and model-only native overlay in mounted.py. Real target
PCB and STEP digests remain the evidence identity in both OCC checks.
"""
from pathlib import Path
import sys,hashlib,runpy,json
W=Path(sys.argv[1]).resolve();R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'review/render-assets'));import revision
lock=R/'review/harness-fuse/asset-lock.json';cov=json.loads((W/'coverage.json').read_bytes());assert hashlib.sha256(lock.read_bytes()).hexdigest()==cov['lock_sha256'] and len(json.loads(lock.read_bytes())['placements'])==cov['count']==247
revision.work_lock=lambda p:lock if p.resolve()==W else (_ for _ in ()).throw(ValueError('wrong assembly'))
revision.count=lambda digest:247 if digest==cov['board_sha256'] else (_ for _ in ()).throw(ValueError('wrong copper'))
import verify_native;verify_native.check(W,W/'native-all.step');sys.argv=['interference.py',str(W)];old=sys.stdout
with (W/'solid-fit.json').open('w') as f:
 sys.stdout=f
 try:runpy.run_path(str(R/'manufacturing/size25/interference.py'),run_name='__main__')
 finally:sys.stdout=old
