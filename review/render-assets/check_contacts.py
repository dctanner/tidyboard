#!/usr/bin/env python3
"""Check projected near-seat or below-seat STEP surfaces against actual KiCad pads.
Not a contact-resistance, polarity certification or physical interference check.
Report raw misses (never silently convert misses into exemptions).
"""
import argparse,csv,gzip,json,math
from pathlib import Path
from revision import work_lock
from overlay import HERE,K,registered,require,rotate,vec,world,sha

def check(work):
    manifest=json.loads((work/'surface-samples-manifest.json').read_text());coverage=json.loads((work/'coverage.json').read_text());require(sha(work/'assembled.kicad_pcb')==coverage['assembled_sha256'] and sha(work_lock(work))==manifest['lock_sha256']==coverage['lock_sha256'] and sha(work/'surface-samples.json.gz')==manifest['samples_sha256'] and coverage['trimmed_to220_display_sha256']==manifest['trim_sha256'],'stale samples or overlay');
    pts=json.loads(gzip.decompress((work/'surface-samples.json.gz').read_bytes()));lock=json.loads(work_lock(work).read_text());b=K.LoadBoard(str(work/'assembled.kicad_pcb'));result=[]
    for f in sorted(b.GetFootprints(),key=lambda q:q.GetReference()):
        ref=f.GetReference();rec=lock['placements'].get(ref)
        if not rec:continue
        reg=registered(f,rec)
        if ref=='MODULE1':result.append(dict(ref=ref,pads=4,hit=4,max_pad_center_error_mm=max(reg),missing='',test='four official module bores; two socket axes/pin1 separately checked'));continue
        raw=pts[rec['asset']];ox,oy,oz=rec['offset'];sx,sy,sz=rec['scale'];rz=-rec['rotate'][2];cloud=[[],[]]
        for x,y,z in raw:
            z=z*sz+oz
            if z>.18:continue
            x,y=rotate((x*sx,y*sy),rz);xy=world(f,(ox+x,oy+y));p=K.VECTOR2I(*[round(t*1e6) for t in xy]);cloud[z<-.09].append(p)
        checked=0;missing=[];maxerr=0
        for p in f.Pads():
            n=p.GetNumber();attr=p.GetAttribute()
            if not n or attr not in (K.PAD_ATTRIB_PTH,K.PAD_ATTRIB_SMD):continue
            th=attr==K.PAD_ATTRIB_PTH
            # Exposed-pad thermal vias are a manufacturing feature in a leadless
            # package, not extra through leads. Test the parent SMT land instead.
            if th and p.GetDrillSize().x<.50e6 and any(q.GetNumber()==n and q.GetAttribute()==K.PAD_ATTRIB_SMD for q in f.Pads()):continue
            tested=cloud[int(th)];c=p.GetPosition();box=p.GetBoundingBox();near=[q for q in tested if box.GetLeft()-10000<=q.x<=box.GetRight()+10000 and box.GetTop()-10000<=q.y<=box.GetBottom()+10000];checked+=1
            if not any(p.HitTest(q,10000) for q in near):missing.append(n)
            if near:maxerr=max(maxerr,min(math.hypot(q.x-c.x,q.y-c.y)/1e6 for q in near))
        result.append(dict(ref=ref,pads=checked,hit=checked-len(missing),max_pad_center_error_mm=round(maxerr,4),missing=' '.join(missing),test='near-seat STEP samples vs actual pad polygons, 0.01 mm XY allowance'))
    with (work/'surface-check.csv').open('w',newline='') as dst:
        w=csv.DictWriter(dst,list(result[0]),lineterminator='\n');w.writeheader();w.writerows(result)
    print('surface sampling:',sum(q['hit'] for q in result),'/',sum(q['pads'] for q in result),'pad instances;',[(q['ref'],q['missing']) for q in result if q['missing']]);require(all(not q['missing'] for q in result),'STEP seating sample missing numbered terminal(s); see surface-check.csv');(work/'surface-proof.json').write_text(json.dumps(dict(overlay_sha256=coverage['assembled_sha256'],lock_sha256=coverage['lock_sha256'],report_sha256=sha(work/'surface-check.csv'),samples_manifest_sha256=sha(work/'surface-samples-manifest.json'),refs=len(result),pad_witnesses=sum(q['hit'] for q in result),missing=[]),indent=2)+'\n');return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);check(**vars(p.parse_args()))
