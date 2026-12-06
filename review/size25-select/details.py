"""Selected-board supplement: drive actual KiCad cameras to the bottom fuseholder and the separate east host. No notional fuse blade, cable or modified electrical geometry."""
import hashlib,json,math,os,shutil,subprocess,sys
from pathlib import Path
import pcbnew as k
from PIL import Image,ImageDraw,ImageFont
w,d=map(Path,sys.argv[1:]); assert not d.exists() and not d.resolve().is_relative_to(Path.cwd());d.mkdir(mode=0o700); sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest(); m=json.loads((w/'coverage.json').read_text()); proof=json.loads((w/'native-proof.json').read_text());assert proof['occurrences']==248 and not proof['unresolved'] and m['assembled_sha256']==proof['assembled_sha256']==sha(w/'assembled.kicad_pcb')
bfile=d/'assembled.kicad_pcb';shutil.copyfile(w/'assembled.kicad_pcb',bfile);b=k.LoadBoard(str(bfile));fs={f.GetReference():f for f in b.GetFootprints()};bb=b.GetBoardEdgesBoundingBox();center=bb.GetCenter(); docs=[]; font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',21);env=os.environ.copy();env.update(TMPDIR=str(d),KICAD_CONFIG_HOME=str(d/'cfg'),XDG_CACHE_HOME=str(d/'cache'));shutil.copytree(w/'cfg',d/'cfg');ki=Path(os.environ['KICAD_PATH']).parents[1];pre=['bwrap','--bind','/','/','--ro-bind',str(ki/'lib/x86_64-linux-gnu/kicad/plugins/3d'),'/usr/lib/x86_64-linux-gnu/kicad/plugins/3d']
for ref,desc in [('F201','underside 3568 holder | system blade omitted; bottom hatch required'),('J530','USB 2.0 high-speed host | J611 is the SuperSpeed host; J610 is service')]:
    f=fs[ref];p=f.GetPosition();face='bottom' if f.IsFlipped() else 'top';pv=f' {(p.x-center.x)/10000000:.5f},{(center.y-p.y)/10000000:.5f},0'; out=d/(ref+'.png');cmd=pre+['kicad-cli','pcb','render','--width','1400','--height','960','--quality','high','--background','opaque','--light-top','.65','--light-bottom','.65','--light-side','.38','--light-camera','.40','--side',face,'--rotate','30,0,12','--zoom','2.6','--pivot',pv,'-o',str(out),str(bfile)]
    with (d/(ref+'.log')).open('w') as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True,env=env)
    assert not any(s in (d/(ref+'.log')).read_text().lower() for s in ('failed to load','model not found','could not load','unable to load'))
    with Image.open(out) as im:
        v=Image.new('RGB',(1400,1032),(20,30,40));v.paste(im,(0,72));dr=ImageDraw.Draw(v);dr.text((14,6),ref+' | '+desc,font=font,fill='white');dr.text((14,37),m['board_sha256'][:16]+' | all 247 fitted references + CM5R5 | inspection only, DO NOT BUILD',font=font,fill='#bbcedf');v.save(out)
    docs.append(dict(ref=ref,image=out.name,sha256=sha(out),description=desc,side=face,center_mm=[p.x/1e6,p.y/1e6],pivot=pv.strip()))
(d/'details.json').write_text(json.dumps(dict(board_sha256=m['board_sha256'],overlay_sha256=sha(bfile),details=docs),indent=2)+'\n')
