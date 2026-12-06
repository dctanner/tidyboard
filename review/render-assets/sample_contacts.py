#!/usr/bin/env python3
"""Private CAD check, build123d 0.11.1. Sample real STEP surfaces (not declared bounds).
Only copied locally in private scratch; never commit the resulting point cache.
"""
import argparse,gzip,json,hashlib
from pathlib import Path
from build123d import import_step
from revision import work_lock
HERE=Path(__file__).resolve().parent

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def sample(work,cache,lib):
    lock=json.loads(work_lock(work).read_text());coverage=json.loads((work/'coverage.json').read_text());assert coverage['lock_sha256']==sha(work_lock(work));work=work.resolve();assert not work.is_relative_to(HERE.parents[1]);samples={}
    for key,a in lock['assets'].items():
        if a['kind']=='manufacturer':continue # 4 actual hole witnesses checked separately
        p=({'catalog':cache,'library':lib,'drawing':HERE/'drawings'}[a['kind']])/a['file'];p=(work/'TO-220-render-trim.step' if key=='library:TO-220-3_Vertical' else work/'JST-VH-display-tin.step' if key=='catalog:C160315' else p);expected=coverage['trimmed_to220_display_sha256'] if key=='library:TO-220-3_Vertical' else coverage['tin_vh_display_sha256'] if key=='catalog:C160315' else a['sha256'];assert sha(p)==expected,key;shape=import_step(str(p));cloud=set();skipped=0
        for face in shape.faces():
            try:V,tris=face.tessellate(.07,.25)
            except (AttributeError,RuntimeError):skipped+=1;continue
            pts=[(v.X,v.Y,v.Z) for v in V];cloud.update(tuple(round(q,3) for q in pt) for pt in pts)
            for tri in tris:
                t=[pts[i] for i in tri];cloud.add(tuple(round(sum(q)/3,3) for q in zip(*t)))
        if skipped:print(key,'degenerate/unmeshed faces omitted from sample:',skipped,flush=True)
        assert cloud,key
        samples[key]=sorted(cloud)
    path=work/'surface-samples.json.gz';path.write_bytes(gzip.compress(json.dumps(samples,separators=(',',':')).encode(),mtime=0));(work/'surface-samples-manifest.json').write_text(json.dumps(dict(lock_sha256=coverage['lock_sha256'],trim_sha256=coverage['trimmed_to220_display_sha256'],samples_sha256=sha(path)),indent=2)+'\n');print('Sampled',len(samples),'actual STEP shapes')
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--work',type=Path,required=True);ap.add_argument('--cache',type=Path,required=True);ap.add_argument('--lib',type=Path,default=Path('/usr/share/kicad/3dmodels'));sample(**vars(ap.parse_args()))
