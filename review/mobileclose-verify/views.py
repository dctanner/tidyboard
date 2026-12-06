"""Render THIS board with fitted, pose-checked prior assets and new package models. Local only, no procurement. Not a STEP fit approval."""
from pathlib import Path
import os,json,sys,hashlib,subprocess,shutil
from PIL import Image,ImageDraw,ImageFont
import pcbnew as k
D=Path(__file__).resolve().parent;R=D.parents[1];H=R/'hardware';variant='mobileclose-verify';B=H/variant/'tidyboard.kicad_pcb';W=Path(sys.argv[1]);W.mkdir(exist_ok=True,parents=True);out=D/'views';out.mkdir(exist_ok=True,parents=True);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();prev=Path('/var/tmp/tb-harness-reloc/model/assembled.kicad_pcb');assert sha(prev)=='9376c14ce4a2b027847892dab78d317afda0adc54632011babf2ae4d4777c8ac';old=k.LoadBoard(str(prev));b=k.LoadBoard(str(B));fps={f.GetReference():f for f in b.GetFootprints()};orig={f.GetReference():f for f in old.GetFootprints()};models={};gray=(.67,.66,.63);black=(.13,.12,.11);tan=(.71,.52,.31)
# Local body + termination solids, dimensions in mm; WRL uses 0.1in units. They are illustrated nominal packages, NOT exact vendor solids.
def body(ref,parts):
 p=W/(ref+'.wrl');s='#VRML V2.0 utf8\n'
 for x,y,z,w,h,t,col in parts:
  dims=' '.join(f'{i/2.54:.6f}' for i in (w,h,t));pos=' '.join(f'{i/2.54:.6f}' for i in (x,y,z));color=' '.join(map(str,col));s+=f'Transform {{ translation {pos} children [ Shape {{ appearance Appearance {{ material Material {{ diffuseColor {color} }} }} geometry Box {{ size {dims} }} }} ] }}\n'
 p.write_text(s);return p
custom={'Y960':body('SiT1534-J',[(0,0,.30,2,1.2,.52,black)]+[(x,y,.04,w,h,.08,gray) for x,y,w,h in [(-.8,0,.38,1.0),(-.1,-.43,.2,.24),(.8,0,.38,1.0),(.1,.43,.2,.24)]]), 'Y940':body('CSTCR8M00',[(0,0,.61,4.5,2,1.08,tan)]+[(x,0,.1,.65,2,.2,gray) for x in (-1.5,0,1.5)]), 'R960':body('WSK2512-10m',[(0,0,.38,6.35,3.18,.55,black)]+[(x,y,.25,1.19,1.45,.5,gray) for x in (-2.58,2.58) for y in (-.84,.84)])}
if variant=='mobile7-local':custom['R936']=body('WSK2512-L5000',[(0,0,.34,6.35,3.18,.58,black)]+[(x,y,.12,2.66,1.40,.23,gray) for x in (-1.84,1.84) for y in (-.84,.84)])
custom={'R930':body('WSK251210',[(0,0,.58,6.35,3.18,.96,black)]+[(x,y,.12,1.15,1.43,.23,gray) for x in (-2.6,2.6) for y in (-.84,.84)])}
for r,f in fps.items():
 if r in orig:
  src=orig[r];assert f.GetPosition()==src.GetPosition() and f.IsFlipped()==src.IsFlipped() and abs(f.GetOrientationDegrees()-src.GetOrientationDegrees())<1e-5,(r,'pose drift');assert f.GetFPIDAsString()==src.GetFPIDAsString(),r
  ms=src.Models();basis='prior exact-revision fitted asset at unchanged pose; RC replacement same package' if r in ('C908','R918') else 'prior fitted asset at unchanged pose'
 else:
  ms=f.Models();basis='RDL0020A maximum package envelope; not an internal or vendor model' if r=='U635' else 'KiCad package family matched to fitted land pattern, not individual vendor solid';
 if r in ('R930','R970','R971'):
  custom[r]=body('WSK2512-T119',[(0,0,.355,6.35,3.18,.56,black)]+[(x,y,.12,1.19,1.40,.23,gray) for x in (-2.58,2.58) for y in (-.84,.84)])
 if r in custom:
  a=k.FP_3DMODEL();a.m_Filename=str(custom[r].resolve());ms=[a];basis='illustrated dimensioned package; not vendor STEP'
 chosen=[]
 for m0 in ms:
  p=Path(m0.m_Filename.replace('${KIPRJMOD}',str(B.parent)).replace('${KICAD9_3DMODEL_DIR}','/usr/share/kicad/3dmodels').replace('${KICAD10_3DMODEL_DIR}','/usr/share/kicad/3dmodels'));assert p.is_file(),(r,p);chosen.append((m0,str(p)))
 # Copy source models before deleting the footprint's model list.
 if r in orig or r in custom:
  f.Models().clear()
  for item,p in chosen:item.m_Filename=p;f.Models().push_back(item)
 else:
  for i,(_,p) in enumerate(chosen):f.Models()[i].m_Filename=p
 if chosen:models[r]={'asset':Path(chosen[0][1]).name,'sha256':sha(chosen[0][1]),'basis':basis}
assert all(r in models for r in ['MODULE1','J530','J611','K301','U635','R930','R934','U934','U931','U935','C639','C640','U940','Y940','J940','R970','R971','U970','U971','U941']) and 'J301' not in models
ov=W/'assembled.kicad_pcb';k.SaveBoard(str(ov),b);center=b.GetBoardEdgesBoundingBox().GetCenter();man={'board_sha256':sha(B),'overlay_sha256':sha(ov),'models':models,'views':[]};env=os.environ.copy();env['KICAD_CONFIG_HOME']=str(W/'cfg');env['XDG_CACHE_HOME']=str(W/'cache');env['KICAD10_3DMODEL_DIR']=env['KICAD9_3DMODEL_DIR']='/usr/share/kicad/3dmodels';pl=Path(env['KICAD_PATH']).parents[1]/'lib/x86_64-linux-gnu/kicad/plugins/3d';pre=['bwrap','--bind','/','/','--ro-bind',str(pl),'/usr/lib/x86_64-linux-gnu/kicad/plugins/3d'];
for name,side,angle,zoom,center2 in [('carrier-top','top','26,0,18',.88,None),('carrier-cm5','bottom','26,0,-16',.88,None),('control','top','12,0,5',2.1,(198,148)),('control-bottom','bottom','12,0,5',2.1,(198,148)),('two-monitors','top','8,0,-12',2.1,(145,109))]+([('local-shunt','top','8,0,-15',3.0,(144,138))] if variant=='mobile7-local' else []):
 pivot='0,0,0' if center2 is None else f'{(center2[0]-center.x/1e6)/10},{(center.y/1e6-center2[1])/10},0';img=W/(name+'.png');log=W/(name+'.log');
 with log.open('w') as l:subprocess.run(pre+['kicad-cli','pcb','render','--side',side,'--width','1400','--height','1050','--quality','high','--background','opaque','--light-top','.65','--light-bottom','.65','--light-side','.38','--light-camera','.40','--rotate',angle,'--zoom',str(zoom),'--pivot',pivot,'-o',str(img),str(ov)],env=env,stdout=l,stderr=subprocess.STDOUT,check=True)
 assert not any(x in log.read_text().lower() for x in ('failed to load','could not load','unable to load','model not found'))
 im=Image.open(img).convert('RGB');canvas=Image.new('RGB',(1400,1108),(20,33,43));canvas.paste(im,(0,58));d=ImageDraw.Draw(canvas);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',21);d.text((20,14),f'COMBINED TRIAL   {side.upper()}  |  {sha(B)[:12]}  |  CM5 R5 installed   •   P0 HOLD — DO NOT BUILD',font=font,fill='white');file=W/(name+'.jpg');canvas.save(file,quality=88);man['views'].append({'image':file.name,'sha256':sha(file),'pivot_cm':pivot,'angle':angle,'zoom':zoom})
(out/'manifest.json').write_text(json.dumps(man,indent=1)+'\n');print(len(models),'populated models incl CM5;',len(man['views']),'views')
