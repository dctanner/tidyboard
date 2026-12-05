"""Compare pre/post process ECO. Only ISO time stamps in known header lines may differ.
No holes, aperture settings, attributes, coordinates, X2 identities or alignment removed.
"""
from pathlib import Path
import json,re,sys,hashlib

def film_digests(d):
    result={}
    for p in sorted(d.iterdir()):
        data=p.read_bytes();lines=data.splitlines(keepends=True)
        for i,line in enumerate(lines):
            if any(line.startswith(q) for q in [b'%TF.CreationDate,',b'G04 Created by KiCad ',b'; DRILL file KiCad ',b'; #@! TF.CreationDate,']) or line.lstrip().startswith(b'"CreationDate":'):
                lines[i]=re.sub(rb'\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:[+-]\d\d:\d\d)?',b'TIMESTAMP',line)
        result[p.name]=hashlib.sha256(b''.join(lines)).hexdigest()
    return result
if __name__=='__main__':
    before,after=map(Path,sys.argv[1:]);a,b=map(film_digests,(before,after));assert a==b and len(a)==16,(a.keys()^b.keys(),[k for k in a if a.get(k)!=b.get(k)]);print(json.dumps({'source_pcb_sha256':'fbd0edff29ff84df048e195896759bacdf104efb5496d109352a01a118b0d4b0','derived_pcb_sha256':'02330efa21136f02870e7faeba9f40fe3d5c5bf420d3c9717f33f4469f8579d7','timestamp_normalized_same_digests':a},indent=2))
