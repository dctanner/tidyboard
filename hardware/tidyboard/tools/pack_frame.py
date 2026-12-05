#!/usr/bin/env python3
"""Independent supplier-index audit. Never rewrite the failing raw orientation
match: local CN1.1 is a local Argo number, not catalog position 1 on the CM5.
Use factual package IDs/coordinates privately; do not redistribute models."""
import argparse,cmath,csv,hashlib,json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'manufacturing/final'));from orient import fit

def run(p,data):
 raw=p.read_bytes();sha=hashlib.sha256(raw).hexdigest();assert sha=='330970bcc1de3669b6d349995f8aff39b8756f9e32c53283ce5be68866cc5f85','re-review supplier frame revision'
 doc=json.loads(raw)['result']['packageDetail']['dataStr'];o=complex(float(doc['head']['x']),float(doc['head']['y']));src={}
 for shape in doc['shape']:
    v=shape.split('~');
    if v[0]=='PAD' and v[8]:src[int(v[8])]=-((complex(float(v[2]),float(v[3]))-o)*.254).conjugate()
 assert set(src)==set(range(1,101));pads=list(csv.DictReader((data/'lands.csv').open()));out=[]
 for ref in ('CN1','CN2'):
    target={int(t['pad']):complex(float(t['pcb_x_mm']),float(t['pcb_y_mm'])) for t in pads if t['ref']==ref}
    # Supplier uses odd/even opposed rows; Argo walks first row and comes back down second row.
    remap={i:2*i-1 if i<=50 else 2*(101-i) for i in target};assert set(remap.values())==set(src)
    wrong=fit(src,target)[2];offset,rot,res=fit({i:src[n] for i,n in remap.items()},target);assert wrong>10 and .21<res<.23 and abs(abs(math.degrees(cmath.phase(rot)))-180)<.05
    out.append(dict(ref=ref,raw_residual_mm=wrong,remapped_residual_mm=res,engineering_origin_mm=[offset.real,offset.imag],positive_supplier_ids=[remap[i] for i in range(57,63)] if ref=='CN1' else [],note='Residual ~0.22 mm from covered-inward copper in catalog land vs exposed 0.70 mm land center on official R2. Not machine rotation approval.'))
 return dict(public_package_sha256=sha,numbering='local i=1..50 -> supplier 2i-1; i=51..100 -> supplier 2(101-i); verify physical keyed face/mark on sample',release='HOLD',results=out)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('C7435219_json',type=Path);p.add_argument('--data',type=Path,default=ROOT/'manufacturing/final/data');a=p.parse_args();print(json.dumps(run(a.C7435219_json,a.data),indent=2))
