#!/usr/bin/env python3
"""Optional: compare indexed numbered lands to a public package frame with no board data sent.
No footprints/models redistributed. NOT feeder rotation, solder fit, supplier CAM or nozzle center approval.
"""
import argparse,cmath,collections,concurrent.futures,csv,hashlib,json,math,re,time,urllib.request
from pathlib import Path
H=Path(__file__).resolve().parent

def read(p):
    with p.open() as f:return list(csv.DictReader(f))

def fit(src,dst):
    keys=sorted(src.keys()&dst.keys()); assert len(keys)>=2
    a=sum(src[k] for k in keys)/len(keys);b=sum(dst[k] for k in keys)/len(keys)
    dot=sum((dst[k]-b)*(src[k]-a).conjugate() for k in keys);assert abs(dot)>1e-8
    rot=dot/abs(dot);origin=b-rot*a
    return origin,rot,max(abs(rot*src[k]+origin-dst[k]) for k in keys)

def fetch(cache,code):
    if not re.fullmatch(r'C[0-9]+',code):raise ValueError(code)
    file=cache/(code+'.json');
    if file.exists():return
    for _ in range(2):
        try:
            req=urllib.request.Request('https://easyeda.com/api/products/'+code+'/components?version=6.5.1',headers={'User-Agent':'engineering-package-review/1.0'})
            with urllib.request.urlopen(req,timeout=12) as f: raw=f.read()
            json.loads(raw);file.write_bytes(raw);return
        except (OSError,ValueError):time.sleep(.5)

def audit(d,cache,download=False):
    bom={x['ref']:x for x in read(d/'bom-per-ref.csv') if x['population']=='fit'}; poses={x['ref']:x for x in read(d/'placement-review.csv')};cad=collections.defaultdict(lambda:collections.defaultdict(list))
    for p in read(d/'lands.csv'):cad[p['ref']][p['pad']].append(complex(float(p['pcb_x_mm']),float(p['pcb_y_mm'])))
    cache.mkdir(parents=True,exist_ok=True); codes=sorted({x['lcsc'] for x in bom.values()}-{''})
    if download:
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:list(ex.map(lambda c:fetch(cache,c),codes))
    results=[]
    for ref,row in bom.items():
        c=row['lcsc'];file=cache/(c+'.json');p=poses[ref];rec=dict(ref=ref,lcsc=c,side=p['side'],catalog_uuid='',source_sha256='',matched_pad_ids=0,catalog_pad_ids=0,cad_pad_ids=len(cad[ref]),max_land_center_residual_mm='',catalog_origin_board_x_mm='',catalog_origin_board_y_mm='',catalog_frame_ccw_top_deg_after_bottom_mirror_x='',frame_status='no catalog frame',machine_release='HOLD');results.append(rec)
        if not file.exists():continue
        raw=file.read_bytes();rec['source_sha256']=hashlib.sha256(raw).hexdigest()
        try:
            result=json.loads(raw)['result'];pkg=result['packageDetail'];doc=pkg['dataStr'];hd=doc['head'];rec['catalog_uuid']=pkg['uuid'];origin=complex(float(hd['x']),float(hd['y']));rawpads=collections.defaultdict(list)
            for s in doc['shape']:
                v=s.split('~');
                if v[0]!='PAD' or not v[8]:continue
                if v[6] not in ('1','11'):continue # top or through-hole vendor library frame
                z=(complex(float(v[2]),float(v[3]))-origin)*.254
                if p['side']=='Bottom':z=-z.conjugate() # mirror X (left/right), global board view
                rawpads[v[8]].append(z)
        except (TypeError,ValueError,KeyError,IndexError):continue
        dst={k:sum(ps)/len(ps) for k,ps in cad[ref].items()};src={k:sum(ps)/len(ps) for k,ps in rawpads.items()};common=dst.keys()&src.keys();rec.update(catalog_pad_ids=len(src),matched_pad_ids=len(common))
        if set(src)!=set(dst) or len(common)<2:rec['frame_status']='mismatched pad ID sets; manual';continue
        try:offset,rot,err=fit(src,dst)
        except AssertionError:rec['frame_status']='degenerate; manual';continue
        rec['max_land_center_residual_mm']=round(err,5)
        if err>.35:rec['frame_status']='center residual >0.35mm; manual';continue
        rec.update(catalog_origin_board_x_mm=round(offset.real,5),catalog_origin_board_y_mm=round(offset.imag,5),catalog_frame_ccw_top_deg_after_bottom_mirror_x=round((-math.degrees(cmath.phase(rot)))%360,4),frame_status='indexed land frame only')
    with (d/'orientation-review.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,results[0],lineterminator='\n');w.writeheader();w.writerows(results)
    print(dict(collections.Counter(r['frame_status'] for r in results)))
if __name__=='__main__':
    q=argparse.ArgumentParser();q.add_argument('--cache',required=True,type=Path);q.add_argument('--fetch',action='store_true',help='GET public catalog numbers only; no design transmitted');q.add_argument('--data',type=Path,default=H/'data');a=q.parse_args();audit(a.data,a.cache,a.fetch)
