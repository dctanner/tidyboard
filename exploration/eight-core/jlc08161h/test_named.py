"""Positive checks of a real named physical stack and negative tests of both old native and tampered CAM. Not a release test."""
from pathlib import Path
import tempfile,json,gzip,sys,shutil,os
from audit import check,D,R,H,fab
B=D/'tidyboard.kicad_pcb'; W=Path(sys.argv[1]); C=W/'films';r=lambda n:json.loads((W/n).read_text());t=check(B,W);j=r('cam.json');assert all(j.get(n)==v for n,v in t.items());assert H(B)=='5608ef7b35eeb219de75c3f9b0a71b5f2243fe4815954aba4dde191561374c63';assert j['stack_id']=='JLC08161H-3313' and j['supplier_code']=='202604290503317156' and len(j['files'])==18;assert j['pin_identities']==1056 and j['named_nets']==322 and j['physical_named_islands']==709 and len(j['open_nets'])==149 and not j['shorts'] and not j['all_single_pure'] and j['padless_or_mislabelled_route_observations']==1;u=r('source-components.json');assert not(u['native_only'] or u['film_only']);assert r('register.json')['size_eligible_8L'] and r('register.json')['films_sha256']==j['files'];assert r('coupon.json')['board_sha256']==H(B) and len(r('coupon.json')['corners'])==4
for l in ['saved','refill']:
 d=r(l+'.json');assert d['violations']==[] and d['schematic_parity']==[] and len(d['unconnected_items'])==388
sys.path.insert(0,str(R/'manufacturing/assembly'));from importlib.util import spec_from_file_location,module_from_spec
sp=spec_from_file_location('baseline_audit',R/'manufacturing/assembly/audit.py');m=module_from_spec(sp);sp.loader.exec_module(m);assert m.erc(r('erc.json'))==m.erc(json.loads(gzip.decompress((R/'review/exact95/native/erc.json.gz').read_bytes())))
try:fab.native(D.parent/'unverified/tidyboard.kicad_pcb')
except ValueError:pass
else:raise AssertionError('superseded generic stack admitted')
with tempfile.TemporaryDirectory(dir=W.parent) as h:
 cam=Path(h);job=fab.one(C,'*.gbrjob');obj=json.loads(job.read_text());row=next(o for o in obj['MaterialStackup'] if o.get('Material')=='2116');row['Thickness']=.3578;(cam/job.name).write_text(json.dumps(obj));
 for f in C.iterdir():
  if f!=job:(cam/f.name).symlink_to(f.resolve())
 try:fab.files(cam,8)
 except ValueError:pass
 else:raise AssertionError('tampered dielectric passed')
print('Verified named 8-Cu source/films/job, unchanged ERC identities, 149 split nets / one padless fragment. Old native and +1 um wrong job rejected. NO BUILD.')
