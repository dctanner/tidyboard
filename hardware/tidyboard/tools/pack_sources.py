#!/usr/bin/env python3
"""Read official vendor files; save no proprietary CAD to the repository.
Usage: python3 pack_sources.py CACHE [--download] ; factual report on stdout.
"""
import argparse,csv,hashlib,json,math,urllib.request,zipfile
from pathlib import Path
from sexpr import parse,kids,kid,prop,val
D=Path(__file__).resolve().parents[1]
AM='https://www.amphenol-cs.cn/media/wysiwyg/files/'
FILES={
 'cm5.pdf':('47f4eada50a7e0cf4807ecb60a02774b9c151739e2d2b4df1c5315ac7ff21f92','https://datasheets.raspberrypi.com/cm5/cm5-datasheet.pdf'),
 'io.zip':('48b14a6757b0edc0ac110331445f35a4212b5ce432bdcec6605c99431b59496b','https://pip-assets.raspberrypi.com/categories/1098-design-files/documents/RP-008099-DD-1-CM5%20IO%20Board,%20revision%202,%20KiCAD%20files..zip'),
 'module.zip':('2b4d26c6b30607c68099ad60df6fb8b8c8d04e9461f325c7c77dc421d2855005','https://pip-assets.raspberrypi.com/categories/1096-design-files/documents/RP-007222-DD-2-rpi-cm5%203D_STEP.zip'),
 '10164227.pdf':('0edf3ab9304f0f7ada1f79187e60ea6c6f593dd8ed81827d6e96e9b827e68b02',AM+'drawing/10164227.pdf'),
 '10164228.pdf':('4eff1f936ce831b28b5922ddaa61c9e58a5b3766786b31713d71eea37a4d3ed2',AM+'drawing/10164228.pdf'),
 'gs-12-1404.pdf':('1df88686d69b3f32418b9bb191d23962c41d3bd7c6d07d92896ec0a320c02a12',AM+'documentation/gs-12-1404.pdf')}

def run(cache,download):
 cache.mkdir(exist_ok=True,parents=True)
 for name,(expected,url) in FILES.items():
    p=cache/name
    if download and not p.exists():p.write_bytes(urllib.request.urlopen(url,timeout=45).read())
    assert hashlib.sha256(p.read_bytes()).hexdigest()==expected,(name,'vendor revision changed: re-review')
 with zipfile.ZipFile(cache/'io.zip') as z:b=parse(z.read('CM5IO.kicad_pcb').decode())
 with zipfile.ZipFile(cache/'module.zip') as z:
    model=z.read(next(n for n in z.namelist() if n.endswith('CM5R5-3dsteps.step')));assert b"PRODUCT('10164228-1001A1RLF.stp'" in model
 f=next(x for x in kids(b,'footprint') if prop(x,'Reference')[2]=='"Module1"');assert len([m for m in kids(f,'model') if '10164227-1001a1rlf' in m[1]])==2
 native=parse((D/'tidyboard.kicad_pcb').read_text()); fs={val(prop(x,'Reference')[2]):x for x in kids(native,'footprint')}
 maps=list(csv.DictReader((D.parent/'carrier/cm5-pads.csv').open()));io={int(val(p[1])):p for p in kids(f,'pad') if kids(p,'net')};assert set(io)==set(range(1,201));groups={}
 # Register the OFFICIAL module FP's holes to the native bottom-face MODULE1 datum,
 # not connector centers fitted individually (which would hide intersocket placement error).
 datum=kid(fs['MODULE1'],'at');assert datum[3]=='90';ox,oy=map(float,datum[1:3]);xy_err=[]
 assert {(float(kid(p,'at')[1]),float(kid(p,'at')[2])) for p in kids(f,'pad') if p[2]=='np_thru_hole'}=={(0.,0.),(0.,-48.),(33.,0.),(33.,-48.)}
 assert {(float(kid(p,'at')[1]),-float(kid(p,'at')[2])) for p in kids(fs['MODULE1'],'pad') if p[2]=='np_thru_hole'}=={(0.,0.),(0.,-48.),(33.,0.),(33.,-48.)}
 for row in maps:
    n=int(row['cm5_module_pin']); ref=row['connector'];fp=fs[ref];assert kid(fp,'layer')[1]=='"B.Cu"' and len(kid(fp,'at'))==3
    p=next(p for p in kids(fp,'pad') if val(p[1])==row['footprint_pad']);u,v=map(float,kid(io[n],'at')[1:3]);fx,fy=map(float,kid(fp,'at')[1:3]);px,py=map(float,kid(p,'at')[1:3]);xy_err.append(math.hypot(fx+px-(ox-v),fy+py-(oy-u)))
    if val(prop(fp,'Value')[2])=='10164227-1004A1RLF':assert kid(p,'size')[1:]==kid(io[n],'size')[1:]==['0.2','0.7'] and val(kid(p,'solder_paste_margin_ratio')[1])=='-0.052786'
 assert len(xy_err)==200 and max(xy_err)<.025
 for name,io_net,local in [('positive','/+5v','+5V'),('return','GND','GND')]:
    cert={n for n,p in io.items() if val(kid(p,'net')[-1])==io_net};mapped={};actual=set()
    for row in maps:
        ref=row['connector'];pad=row['footprint_pad'];n=int(row['cm5_module_pin']);p=next(p for p in kids(fs[ref],'pad') if val(p[1])==pad)
        if val(kid(p,'net')[-1])==local:actual.add(n);mapped[ref+'.'+pad]=n
    assert actual==cert;groups[name]=mapped
 return {'source_sha256':{k:v[0] for k,v in FILES.items()},'module_revision':'R5','CM5_plug':'10164228-1001A1RLF','CM5IO_R2_socket':'10164227-1001A1RLF','carrier_4mm_socket':'10164227-1004A1RLF','all_200_pad_centers_max_error_to_official_holes_mm':round(max(xy_err),6),'endpoints':groups,'spec':'GS-12-1404 rev E: 0.3 A on ALL contacts simultaneously; §6.4 in series, <=30 C rise. Not a grouped CM5 allowance.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('cache',type=Path);p.add_argument('--download',action='store_true');a=p.parse_args();print(json.dumps(run(a.cache,a.download),indent=2))
