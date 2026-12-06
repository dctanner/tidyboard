"""Native oblique artwork with simple dimensioned shunt bodies only. NO catalog imagery or vendor models. Use new disk scratch."""
from pathlib import Path
import sys,hashlib,json,subprocess,os
import pcbnew as k
from PIL import Image,ImageDraw,ImageFont
D=Path(__file__).resolve().parent;B=D.parents[1]/'hardware/mobileclose-verify/tidyboard.kicad_pcb';w=Path(sys.argv[1]).resolve();w.mkdir();v=D/'views';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();b=k.LoadBoard(str(B));body=w/'shunt.wrl';body.write_text('#VRML V2.0 utf8\nTransform { translation 0 0 0.125 children [ Shape { appearance Appearance { material Material { diffuseColor 0.14 0.14 0.14 }} geometry Box { size 2.50 1.252 0.250 }} ]}\n')
for f in b.GetFootprints():
 f.Models().clear()
 if f.GetReference() in ('R930','R970','R971'):
  a=k.FP_3DMODEL();a.m_Filename=str(body);f.Models().push_back(a)
ov=w/'artwork.kicad_pcb';k.SaveBoard(str(ov),b);a=[];env=os.environ.copy();env['KICAD_CONFIG_HOME']=str(w/'cfg');env['XDG_CACHE_HOME']=str(w/'cache');pl=Path(env['KICAD_PATH']).parents[1]/'lib/x86_64-linux-gnu/kicad/plugins/3d';pre=['bwrap','--bind','/','/','--ro-bind',str(pl),'/usr/lib/x86_64-linux-gnu/kicad/plugins/3d']
for side,rot in [('top','28,0,18'),('bottom','25,0,-18')]:
 p=w/(side+'.png');subprocess.run(pre+['kicad-cli','pcb','render','--side',side,'--rotate',rot,'--width','1300','--height','1000','--zoom','.91','--quality','high','--background','opaque','-o',str(p),str(ov)],env=env,check=True);im=Image.open(p).convert('RGB');out=Image.new('RGB',(1300,1050),'#132530');out.paste(im,(0,50));ImageDraw.Draw(out).text((20,13),f'INSPECTION | Native artwork {side}   {sha(B)[:16]}   •   shunt envelopes only; not an assembly model',font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',21),fill='white');p=v/('artwork-'+side+'.jpg');out.save(p,quality=88);a.append(dict(file=p.name,sha256=sha(p),side=side,rotate=rot))
(v/'artwork-registration.json').write_text(json.dumps(dict(board_sha256=sha(B),overlay_sha256=sha(ov),images=a),indent=1)+'\n')
