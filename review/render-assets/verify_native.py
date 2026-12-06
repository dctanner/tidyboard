#!/usr/bin/env python3
"""Read the actual KiCad-exported assembled STEP (components only), independently
recover every reference's rigid registration, face, orientation and installed height.
Needs build123d==0.11.1. Output public-safe scalar observations, not vendor shapes.
"""
import argparse,csv,hashlib,json,math,statistics
from pathlib import Path
from build123d import import_step
from revision import work_lock
HERE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def rz(v,a):
    c=math.cos(math.radians(a));s=math.sin(math.radians(a));return (v[0]*c-v[1]*s,v[0]*s+v[1]*c,v[2])
def flip(v,back):return (v[0],-v[1],-v[2]) if back else v

def check(work,step):
    cov=json.loads((work/'coverage.json').read_text());lock=json.loads(work_lock(work).read_text());require(cov['lock_sha256']==sha(work_lock(work)) and cov['per_ref_sha256']==sha(work/'per-ref.csv'),'stale BOM/pose proof'); native=import_step(str(step));parts=list(native.children);rows=list(csv.DictReader((work/'per-ref.csv').open()));require(len(parts)==len(rows)==cov['count'],'native export occurrence count mismatch');results=[];zsets={True:[],False:[]}
    for r in rows:
        ref=r['ref'];rec=lock['placements'][ref];a=lock['assets'][rec['asset']];label=Path(a['file']).stem.replace('.','_');label='CM5R5-display-soldermask' if ref=='MODULE1' else 'TO-220-render-trim' if rec['asset']=='library:TO-220-3_Vertical' else 'JST-VH-display-tin' if ref=='J401' else label
        back=r['side']=='bottom';ang=float(r['angle_deg']);dx,dy,dz=rz(flip(rec['offset'],back),ang);xy=(float(r['x_mm'])+dx,-float(r['y_mm'])+dy);matches=[p for p in parts if p.label==label and math.dist(tuple(p.location.position)[:2],xy)<.005 and abs(p.location.position.Z-dz-(0 if back else 1.6))<.15];require(len(matches)==1,ref+': missing/ambiguous actual occurrence');p=matches[0];parts.remove(p);loc=p.location;M=loc.wrapped.Transformation();err=0
        if ref=='MODULE1':require(len(p.solids())==1076,'official CM5 native solid count changed')
        if ref=='J104':require(len(p.faces())>=700,'microSD shell/detail geometry missing')
        for col,v in enumerate([(1,0,0),(0,1,0),(0,0,1)],1):
            axis=rz(flip(rz(v,-rec['rotate'][2]),back),ang);err=max(err,math.dist(axis,[M.Value(j,col) for j in range(1,4)]))
        require(err<.00002,ref+': orientation matrix mismatch');seat=loc.position.Z-dz;zsets[back].append(seat);bounds=p.bounding_box();h=seat-bounds.min.Z if back else bounds.max.Z-seat;he=float(rec['height_mm']);require(abs(h-he)<.02,f'{ref}: native height {h:.4f} differs from recipe {he:.4f}');results.append(dict(ref=ref,side=r['side'],placement_xy_error_mm=round(math.dist(tuple(loc.position)[:2],xy),6),orientation_basis_error=round(err,8),height_above_seat_mm=round(h,4),expected_height_mm=he,render_surface_z_mm=round(seat,4)))
    require(not parts,'extra occurrences');seats={}
    for back,zs in zsets.items():
        z=statistics.median(zs);require(max(abs(q-z) for q in zs)<.001,'inconsistent model seating on face');seats['bottom' if back else 'top']=round(z,4)
    require(abs(seats['bottom'])<.15 and abs(seats['top']-1.6)<.15,'unexpected 1.6mm carrier stack seating');
    with (work/'native-occurrences.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,list(results[0]),lineterminator='\n');w.writeheader();w.writerows(results)
    out=dict(board_sha256=cov['board_sha256'],bom_sha256=cov['bom_sha256'],assembled_sha256=cov['assembled_sha256'],occurrences=len(results),unresolved=[],seating_planes_mm=seats,source='KiCad native STEP component-only export; independent OpenCascade read',per_ref_sha256=sha(work/'native-occurrences.csv'));(work/'native-proof.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True);p.add_argument('--step',type=Path,required=True);check(**vars(p.parse_args()))
