"""Local only: matched native views. Requires receipt-bound fitted overlays and model cache."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

import pcbnew as k
from PIL import Image, ImageDraw, ImageFont

D = Path(__file__).resolve().parent
R = D.parents[1]
J = lambda p: json.loads(p.read_bytes())
H = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('private', type=Path, help='new directory outside the repo')
parser.add_argument('--board',choices=('base','bay','bay-increment','power'), help='render one board (processes may share a new private parent)')
parser.add_argument('--compose',action='store_true', help='compose four completed, hash-checked image sets')
args = parser.parse_args()
work = args.private.resolve()
assert not work.is_relative_to(R) and not (args.board and args.compose)
os.umask(0o077)
work.mkdir(parents=True,exist_ok=bool(args.board or args.compose))
lock = J(R/'review/harness-fuse/asset-lock.json')
coverage = J(R/'review/harness-fuse/proof/coverage.json')
assert H(Path('/var/tmp/fit-close/cm5vendor/CM5R5-3dsteps.step')) == lock['assets'][lock['placements']['MODULE1']['asset']]['sha256']
assert subprocess.check_output(['kicad-cli','version'], text=True).strip() == '10.0.8'
plugin = '/lib/x86_64-linux-gnu/kicad/plugins/3d'
cli = ['bwrap','--bind','/','/','--ro-bind',os.environ['TB_KI']+plugin,'/usr'+plugin,'kicad-cli']
camera = [('top','top','0,0,0',.95,None), ('bottom','bottom','0,0,0',.95,None),
          ('angled','bottom','32,0,-22',.84,None), ('relay-and-pack','top','31,0,-16',2.4,('J201','K301')),
          ('fuse-bay','bottom','20,0,-10',2.35,(169.,170.)), ('5V-converter','bottom','25,0,-10',2.5,('U500',))]
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',20)
plate = Image.new('RGB',(4*430,len(camera)*360),'#152531')
draw = ImageDraw.Draw(plate)
index = {}
for col, name in enumerate(('base','bay','bay-increment','power')):
    if args.board and name!=args.board: continue
    if args.compose:
        saved=J(work/name/'views.json'); assert saved['board_sha256']==H(R/'hardware'/({'base':'size25-six','bay':'compact-first-bay','bay-increment':'compact-first-bay-increment','power':'compact-power'}[name])/'tidyboard.kicad_pcb')
        assert len(saved['views'])==len(camera)
        for row,(spec,view) in enumerate(zip(camera,saved['views'])):
            image=work/view['file']; assert H(image)==view['sha256'] and image.name==spec[0]+'.png'
            with Image.open(image) as im:
                photo=im.convert('RGB'); photo.thumbnail((430,324)); loc=(430*col,360*row); plate.paste(photo,(loc[0],loc[1]+35)); draw.text((loc[0]+8,loc[1]+5),f"{name} {saved['board_sha256'][:8]} | {spec[0]}",font=font,fill='white')
        index[name]=saved
        continue
    is_power = name == 'power'
    if is_power:
        m = Path('/var/tmp/pwrcf/fit6')
        src = R/'hardware/compact-power/tidyboard.kicad_pcb'
        assembly = J(R/'review/compact-power/data/assembly.json')
        bom = R/'review/compact-power/data/bom-per-ref.csv'
        native, overlay, step = assembly['board_sha256'],assembly['overlay'],J(R/'review/compact-power/data/solid.json')['step_sha256']
        expected = {ref:a['sha256'] for ref,a in assembly['items'].items()}
    else:
        rec = J(R/'review/compact-route/native'/name/'source-lock.json')
        m,src = Path(rec['private_artifact_dir']),R/rec['board']
        bom = R/'review/harness-fuse/bom/bom-per-ref.csv'
        native, overlay, step = rec['sha256'],rec['model_only_overlay_sha256'],rec['step_sha256']
        expected = {r: coverage['cm5_display_sha256'] if r=='MODULE1' else coverage['tin_vh_display_sha256'] if r=='J401' else coverage['trimmed_to220_display_sha256'] if p['asset']=='library:TO-220-3_Vertical' else lock['assets'][p['asset']]['sha256'] for r,p in lock['placements'].items()}
    assert H(src)==native and H(m/'assembled.kicad_pcb')==overlay and H(m/'native-all.step')==step
    refs = {r['ref'] for r in csv.DictReader(bom.open()) if r['population']=='fit'} | {'MODULE1'}
    assert refs==expected.keys() and len(refs)==(263 if is_power else 247)
    d = work/name; d.mkdir(); b = d/'assembled.kicad_pcb'; shutil.copyfile(m/'assembled.kicad_pcb', b)
    board = k.LoadBoard(str(b)); fps = {}; hashes = {}
    for f in board.GetFootprints():
        models = list(f.Models())
        if models:
            ref = f.GetReference(); assert len(models)==1 and ref not in fps
            asset = Path(models[0].m_Filename)
            if asset not in hashes: hashes[asset]=H(asset)
            assert hashes[asset]==expected[ref], ref
            fps[ref]=f
    assert fps.keys()==refs and expected['MODULE1']==coverage['cm5_display_sha256']
    def xy(pt): return (pt.x/1e6,pt.y/1e6)
    center = xy(board.GetBoardEdgesBoundingBox().GetCenter()); views = []
    env = dict(os.environ, KICAD_CONFIG_HOME=str(d/'cfg'),XDG_CACHE_HOME=str(d/'cache'),TMPDIR=str(d/'tmp'))
    (d/'tmp').mkdir(); (d/'cfg/10.0/colors').mkdir(parents=True); (d/'cfg/10.0/colors/user.json').write_text('{"meta":{"name":"user","version":6}}\n')
    for row,(key,side,angle,zoom,target) in enumerate(camera):
        x,y = center if target is None else target if isinstance(target[0],float) else [sum(coords)/len(coords) for coords in zip(*(xy(fps[r].GetPosition()) for r in target))]
        pivot = f'{(x-center[0])/10:.4f},{(center[1]-y)/10:.4f},0'
        image = d/(key+'.png'); cmd = cli+['pcb','render','--width','1280','--height','960','--quality','high','--background','opaque','--light-camera','.40','--light-side','.38','--light-top','.65','--light-bottom','.65','--side',side,'--rotate',angle,'--zoom',str(zoom),'--pivot',pivot,'-o',str(image),str(b)]
        log = subprocess.run(cmd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,check=True).stdout
        (d/(key+'.log')).write_text(log); assert not any(s in log.lower() for s in ['failed to load','could not load','unable to load','model not found'])
        with Image.open(image) as im:
            photo=im.convert('RGB'); assert photo.width>=1200 and photo.height>=900 and all(hi-lo>140 for lo,hi in photo.getextrema())
            photo.thumbnail((430,324)); loc=(430*col,360*row);plate.paste(photo,(loc[0],loc[1]+35));draw.text((loc[0]+8,loc[1]+5),f'{name} {native[:8]} | {key}',font=font,fill='white')
        views.append(dict(file=f'{name}/{key}.png',sha256=H(image),side=side,rotate=angle,zoom=zoom,pivot_cm=pivot))
        print(name,key,flush=True)
    index[name]=dict(board_sha256=native,bom_sha256=H(bom),overlay_sha256=overlay,step_sha256=step,CM5R5_display_sha256=expected['MODULE1'],fitted=len(refs),views=views)
    (d/'views.json').write_text(json.dumps(index[name],indent=2)+'\n')
if args.board: raise SystemExit(0)
plate.save(work/'comparison.jpg',quality=91)
(work/'views.json').write_text(json.dumps(dict(inspection_only=True,private_work=str(work),plate_sha256=H(work/'comparison.jpg'),boards=index),indent=2)+'\n')
