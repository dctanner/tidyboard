"""Two extra local connector views from the *already proved* private assembly.
Run after render-assets/run.sh; no resolver/download, no native board editing.
"""
from pathlib import Path
import sys,subprocess,os,json
from PIL import Image,ImageDraw,ImageFont
import pcbnew as k
D=Path(__file__).resolve().parent;R=D.parents[1];sys.path.insert(0,str(R/'review/render-assets'));from test_manifest import test,require,sha
W=Path(sys.argv[1]).resolve(); dest=W/'images'; m=json.loads((W/'coverage.json').read_bytes()); label='Exact 95 final | inspection only | DO NOT BUILD'; B=R/'hardware/exact95/tidyboard.kicad_pcb';test(D/'models',dest,B,D/'bom/bom-per-ref.csv',label);overlay=W/'assembled.kicad_pcb';require(sha(overlay)==m['assembled_sha256']==json.loads((D/'models/native-proof.json').read_bytes())['assembled_sha256'],'overlay changed')
b=k.LoadBoard(str(overlay));ctr=b.GetBoardEdgesBoundingBox().GetCenter();ki=Path(os.environ['TB_KI']);pre=[] if ki==Path('/usr') else ['bwrap','--bind','/','/','--ro-bind',str(ki/'lib/x86_64-linux-gnu/kicad/plugins/3d'),'/usr/lib/x86_64-linux-gnu/kicad/plugins/3d'];env={**os.environ,'KICAD_CONFIG_HOME':str(W/'cfg'),'XDG_CACHE_HOME':str(W/'cache'),'TMPDIR':str(W/'tmp')};rows=[]
lock_path=R/'review/render-assets/asset-lock.json';require(sha(lock_path)==m['lock_sha256'],'catalog changed');lock=json.loads(lock_path.read_bytes());seen=set()
for ref,rec in lock['placements'].items():
    asset=rec['asset'];path=Path(b.FindFootprintByReference(ref).Models()[0].m_Filename);want=m['cm5_display_sha256'] if ref=='MODULE1' else m['trimmed_to220_display_sha256'] if asset=='library:TO-220-3_Vertical' else m['tin_vh_display_sha256'] if ref=='J401' else lock['assets'][asset]['sha256']
    if (path,want) not in seen:require(sha(path)==want,'asset changed: '+ref);seen.add((path,want))
for ref in ('J530','HDMI1'):
    f=b.FindFootprintByReference(ref);p=f.GetPosition();pivot=f' {(p.x-ctr.x)/1e7:.4f},{(ctr.y-p.y)/1e7:.4f},0';side='bottom' if f.IsFlipped() else 'top';key='detail-'+ref;png=dest/(key+'.png');cmd=pre+['kicad-cli','pcb','render','--width','1800','--height','1386','--quality','high','--background','opaque','--light-top','0.65','--light-bottom','0.65','--light-side','0.38','--light-camera','0.40','--side',side,'--rotate','30,0,10','--zoom','2.75','--pivot',pivot,'-o',str(png),str(overlay)]
    log=subprocess.run(cmd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,check=True).stdout;(W/(key+'.log')).write_text(log);require(not any(q in log.lower() for q in ['failed to load','could not load','unable to load','model not found']),'model load error: '+ref)
    img=Image.open(png).convert('RGB');band=58;canvas=Image.new('RGB',(img.width,img.height+band),(21,31,40));canvas.paste(img,(0,band));d=ImageDraw.Draw(canvas);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',19);d.text((19,8),label+'  |  '+key.replace('-',' ').upper(),fill='white',font=font);d.text((19,29),f'Board {m["board_sha256"][:16]}   /   CM5R5 installed, 4 mm nominal mate   /   illustrative assembly, not mechanical sign-off',fill=(171,198,207),font=font);canvas.save(png);rows.append(dict(image=png.name,sha256=sha(png),refs=[ref],side=side,rotate='30,0,10',zoom=2.75,pivot_cm=pivot.strip()))
(dest/'details.json').write_text(json.dumps(dict(label=label,board_sha256=sha(B),bom_sha256=m['bom_sha256'],overlay_sha256=sha(overlay),views=rows),indent=2)+'\n')
