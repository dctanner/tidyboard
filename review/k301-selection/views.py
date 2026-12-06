#!/usr/bin/env python3
"""Render locked fitted model overlays with identical cameras; only scalar receipts may leave private work."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

import pcbnew
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
H = HERE.parent / 'harness-fuse'
T = HERE.parent / 'k301-relay/proof'
BOARD = 'hardware/size25-six/tidyboard.kicad_pcb'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p):
    return json.loads(p.read_bytes())


def require(cond, message):
    if not cond:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path, help='new private directory (outside tracked files)')
    parser.add_argument('--incumbent', type=Path, default='/var/tmp/tb-harness-reloc/model')
    parser.add_argument('--trial', type=Path, default='/var/tmp/k301-relay-qfinal')
    args = parser.parse_args()
    work = args.work.resolve()
    require(not work.is_relative_to(ROOT) or work.is_relative_to(ROOT / '.git'), 'private outputs only')
    os.umask(0o077)
    work.mkdir(parents=True, exist_ok=False)
    for name in ('cfg/10.0/colors', 'cache', 'tmp'):
        (work / name).mkdir(parents=True)
    (work / 'cfg/10.0/colors/user.json').write_text('{"meta":{"name":"user","version":6}}\n')
    env = {**os.environ, 'KICAD_CONFIG_HOME': str(work / 'cfg'), 'XDG_CACHE_HOME': str(work / 'cache'), 'TMPDIR': str(work / 'tmp')}
    cli = ['kicad-cli']
    require(subprocess.check_output(cli+['version'], text=True).strip() == '10.0.8', 'KiCad version')
    if env.get('TB_KI') and env['TB_KI'] != '/usr':
        plugins = '/lib/x86_64-linux-gnu/kicad/plugins/3d'
        cli = ['bwrap', '--bind', '/', '/', '--ro-bind', env['TB_KI']+plugins, '/usr'+plugins] + cli
    lock = load(H / 'asset-lock.json')
    incumbent = load(H / 'proof/coverage.json')
    trial = load(T / 'overlay.json')
    basehash = hashlib.sha256(subprocess.check_output(['git', '-C', str(ROOT), 'show', '6556828:'+BOARD])).hexdigest()
    require(basehash == sha(ROOT / BOARD) == incumbent['board_sha256'], 'selected native is not frozen control')
    setups = [('before', args.incumbent, basehash), ('trial', args.trial, trial['board']), ('selected', args.incumbent, basehash)]
    settings = [('carrier', 'top', '32,0,22', '.84', '0,0,0'), ('interlock', 'top', '31,0,-16', '2.5', '2.8175,-3.5100,0')]
    index = dict(inspect_only=True, width=1120, height=864, views=[], plate='comparison.jpg')
    labels = {'before':'6556828  /  INPUT OMRON', 'trial':'TE 1393280-6  /  REJECTED TRIAL', 'selected':'SELECTED  /  RETAINED OMRON'}
    plate = Image.new('RGB', (3*700, 2*600), '#18303f')
    draw = ImageDraw.Draw(plate)
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 22)
    for col, (name, src, boardhash) in enumerate(setups):
        te = name == 'trial'
        bom = T / 'bom-per-ref.csv' if te else H / 'bom/bom-per-ref.csv'
        part = {r['ref']: r for r in csv.DictReader(bom.open()) if r['population']=='fit'}
        require(part['K301']['candidate_mpn'] == ('1393280-6' if te else 'G2RL-1-E-DC12'), 'wrong power relay BOM')
        require(sha(src/'assembled.kicad_pcb') == (trial['model_only_output'] if te else incumbent['assembled_sha256']), 'wrong overlay')
        require(sha(src/'native-all.step') == (load(T/'assembly.json')['native_step_sha256'] if te else load(H/'proof/solid-fit.json')['native_assembly_sha256']), 'wrong native assembly')
        if te:
            require(sha(src/'trial'/BOARD) == boardhash, 'wrong TE copper')
        else:
            require(sha(bom) == incumbent['bom_sha256'], 'wrong incumbent BOM')
        overlay = work/(name+'.kicad_pcb')
        shutil.copyfile(src/'assembled.kicad_pcb', overlay)
        b = pcbnew.LoadBoard(str(overlay))
        fitted = {}
        for f in b.GetFootprints():
            ref = f.GetReference()
            models = list(f.Models())
            if not models:
                continue
            require(len(models)==1 and ref not in fitted, ref)
            key = lock['placements'][ref]['asset']
            expected = (trial['te_step'] if te and ref=='K301' else incumbent['cm5_display_sha256'] if ref=='MODULE1' else incumbent['trimmed_to220_display_sha256'] if key=='library:TO-220-3_Vertical' else incumbent['tin_vh_display_sha256'] if ref=='J401' else lock['assets'][key]['sha256'])
            fitted[ref] = sha(Path(models[0].m_Filename))
            require(fitted[ref]==expected, 'asset drift '+ref)
        require(len(fitted)==247 and fitted.keys()==part.keys()|{'MODULE1'}, 'unmodelled fitted population')
        for row,(view, side, rotate, zoom, pivot) in enumerate(settings):
            file = work/(name+'-'+view+'.png')
            cmd = cli+['pcb','render','--width','1120','--height','864','--quality','high','--background','opaque','--light-top','0.65','--light-bottom','0.65','--light-side','0.38','--light-camera','0.40','--side',side,'--rotate',rotate,'--zoom',zoom,'--pivot',pivot,'-o',str(file),str(overlay)]
            result = subprocess.run(cmd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
            (work/(file.stem+'.log')).write_text(result.stdout)
            require(result.returncode==0 and not any(m in result.stdout.lower() for m in ('failed to load','could not load','unable to load','model not found')), file.stem+' render error')
            photo = Image.open(file).convert('RGB'); photo.thumbnail((700,540)); x,y=col*700,row*600
            plate.paste(photo,(x,y+55)); draw.text((x+12,y+10),labels[name]+'   |   '+view,font=font,fill='white')
            index['views'].append(dict(state=name,camera=view,side=side,rotate=rotate,zoom=zoom,pivot_cm=pivot,file=file.name,sha256=sha(file),board_sha256=boardhash,overlay_sha256=sha(overlay),bom_sha256=sha(bom),fitted=len(fitted),K301_model_sha256=fitted['K301'],CM5_model_sha256=fitted['MODULE1']))
            print(file.name,flush=True)
    plate.save(work/index['plate'],quality=93)
    index['plate_sha256']=sha(work/index['plate'])
    (work/'views.json').write_text(json.dumps(index,indent=2)+'\n')


if __name__=='__main__':
    main()
