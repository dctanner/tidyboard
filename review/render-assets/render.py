#!/usr/bin/env python3
"""Render assembled angles + detail views in a private disk-backed overlay workdir."""
import argparse,json,math,os,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import pcbnew as K
from revision import ECO,work_lock
from overlay import require,sha,vec,HERE

def render(work,label,width=1800,plane_only=False):
    work=work.resolve();m=json.loads((work/'coverage.json').read_text());require(sha(work/'assembled.kicad_pcb')==m['assembled_sha256'] and sha(work/'lifted.kicad_pcb')==m['lifted_sha256'],'overlay changed');require(sha(work/'per-ref.csv')==m['per_ref_sha256'],'poses changed');require(label and len(label)<80,'provide a scope label'); board=K.LoadBoard(str(work/'assembled.kicad_pcb'));center=vec(board.GetBoardEdgesBoundingBox().GetCenter());fps={f.GetReference():f for f in board.GetFootprints()};pre=[]
    native=json.loads((work/'native-proof.json').read_text());require(native['assembled_sha256']==m['assembled_sha256'] and native['board_sha256']==m['board_sha256'] and native['per_ref_sha256']==sha(work/'native-occurrences.csv') and native['occurrences']==m['count'] and not native['unresolved'],'unproved native STEP occurrences');
    proof=json.loads((work/'surface-proof.json').read_text());require(proof['overlay_sha256']==m['assembled_sha256'] and proof['lock_sha256']==m['lock_sha256']==sha(work_lock(work)) and proof['report_sha256']==sha(work/'surface-check.csv') and proof['refs']==m['count'] and not proof['missing'],'unproved surface registration');lock=json.loads(work_lock(work).read_text());verified=set()
    for ref,recipe in lock['placements'].items():
        path=Path(fps[ref].Models()[0].m_Filename);key=recipe['asset'];expected=m['cm5_display_sha256'] if ref=='MODULE1' else m['trimmed_to220_display_sha256'] if key=='library:TO-220-3_Vertical' else m['tin_vh_display_sha256'] if ref=='J401' else lock['assets'][key]['sha256']
        if (path,expected) not in verified:require(sha(path)==expected,'render asset drift: '+ref);verified.add((path,expected))
    # env.sh sets TB_KI as a shell local; KICAD_PATH is exported. Never mix
    # packaged KiCad 10's binary with the host's version 9 CAD importer.
    ki=os.environ.get('TB_KI') or (str(Path(os.environ['KICAD_PATH']).parents[1]) if os.environ.get('KICAD_PATH') else '')
    plugins=Path(ki)/'lib/x86_64-linux-gnu/kicad/plugins/3d'
    if ki and plugins.is_dir() and plugins.resolve()!=Path('/usr/lib/x86_64-linux-gnu/kicad/plugins/3d'):
        pre=['bwrap','--bind','/','/','--ro-bind',str(plugins),'/usr/lib/x86_64-linux-gnu/kicad/plugins/3d']
    def side(r):return 'bottom' if fps[r].IsFlipped() else 'top'
    views=[('top-angle','assembled','top','32,0,22',.84,[]),('bottom-angle','assembled','bottom','32,0,-22',.84,[]),('module-installed','assembled',side('MODULE1'),'19,0,-10',2.05,['CN1','CN2']),('module-lifted','lifted',side('MODULE1'),'57,0,-21',1.24,['CN1','CN2']),('host-detail','assembled',side('J610'),'24,0,6',2.45,['J610','J611']),('power-detail','assembled',side('J201'),'31,0,-16',2.5,['J201','K301']),('j401-detail','assembled',side('J401'),'32,0,12',3.1,['J401']),('j800-detail','assembled',side('J800'),'32,0,-12',3.1,['J800'])];dest=work/'images';dest.mkdir(exist_ok=True);out=[];height=round(width*.77);env=os.environ.copy();env['KICAD_CONFIG_HOME']=str(work/'cfg');env['XDG_CACHE_HOME']=str(work/'cache');env['TMPDIR']=str(work/'tmp');Path(env['TMPDIR']).mkdir(exist_ok=True);cfg=Path(env['KICAD_CONFIG_HOME'])/'10.0/colors';cfg.mkdir(parents=True,exist_ok=True);(cfg/'user.json').write_text('{"meta":{"name":"user","version":6}}\n');
    # Split detail pairs if the candidate moves them to different faces/areas.
    revised=[]
    for name,which,face,ang,zoom,refs in views:
        if name in ('host-detail','power-detail') and (len(set(map(side,refs)))>1 or math.dist(*[vec(fps[r].GetPosition()) for r in refs])>36):
            revised.extend((name+'-'+r,which,side(r),ang,zoom,[r]) for r in refs)
        else:revised.append((name,which,face,ang,zoom,refs))
    if m['board_sha256']==ECO:
        captions={'host-detail-J610':'service-detail-J610','host-detail-J611':'superspeed-host-J611'}
        revised=[(captions.get(name,name),*args) for name,*args in revised]+[('high-speed-host-J530','assembled',side('J530'),'24,0,6',2.45,['J530'])]
    views=[] if plane_only else revised
    views += [(face+'-orthographic','assembled',face,'0,0,0',.95,[]) for face in ('top','bottom')]
    for name,which,face,ang,zoom,refs in views:
        xy=[vec(fps[r].GetPosition()) for r in refs];cx,cy=([sum(c)/len(xy) for c in zip(*xy)] if xy else center);pivot=f' {(cx-center[0])/10:.4f},{(center[1]-cy)/10:.4f},0';file=dest/(name+'.png');cmd=pre+['kicad-cli','pcb','render','--width',str(width),'--height',str(height),'--quality','high','--background','opaque','--light-top','0.65','--light-bottom','0.65','--light-side','0.38','--light-camera','0.40','--side',face,'--rotate',ang,'--zoom',str(zoom),'--pivot',pivot,'-o',str(file),str(work/(which+'.kicad_pcb'))];
        with (work/(name+'.log')).open('w') as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,env=env,check=True)
        msg=(work/(name+'.log')).read_text();require(not any(t in msg.lower() for t in ['failed to load','could not load','unable to load','model not found']),name+' model loading error');img=Image.open(file).convert('RGB');band=max(48,width//31);canvas=Image.new('RGB',(img.width,img.height+band),(21,31,40));canvas.paste(img,(0,band));d=ImageDraw.Draw(canvas);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',max(14,band//3));d.text((band//3,band//7),label+'  |  '+name.replace('-',' ').upper(),fill='white',font=font);d.text((band//3,band//2),f'Board {m["board_sha256"][:16]}   /   CM5R5 '+('lifted +24 mm (diagnostic only)' if which=='lifted' else 'installed, 4 mm nominal mate')+'   /   illustrative assembly, not mechanical sign-off',fill=(171,198,207),font=font);canvas.save(file);out.append(dict(image=name+'.png',sha256=sha(file),refs=refs,side=face,rotate=ang,zoom=zoom,pivot_cm=pivot.strip()));print(name,flush=True)
    (dest/('planes.json' if plane_only else 'images.json')).write_text(json.dumps(dict(label=label,board_sha256=m['board_sha256'],bom_sha256=m['bom_sha256'],overlay_sha256=m['assembled_sha256'],views=out),indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',type=Path,required=True);p.add_argument('--label',required=True);p.add_argument('--width',type=int,default=1800);p.add_argument('--plane-only',action='store_true',help='additional ortho-only pass; separate planes.json manifest');render(**vars(p.parse_args()))
