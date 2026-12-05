"""Create a labelled side map from actual fitted native footprint anchors; not a replacement for native renders."""
from pathlib import Path
import sys,os,csv,collections,hashlib,math
import pcbnew as k
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parent;D=R.parent/'hardware/tidyboard';sys.path.insert(0,str(D/'mechanical'));from make_envelopes import BODIES,NAMES
b=k.LoadBoard(str(D/'tidyboard.kicad_pcb'));im=Image.new('RGB',(1830,1130),'#f6f8fa');draw=ImageDraw.Draw(im);fonts='/usr/share/fonts/truetype/dejavu/'
def f(s,bold=False):return ImageFont.truetype(fonts+('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'),s)
def text(x,y,s,size,col='#173142',bold=False):draw.text((x,y),s,font=f(size,bold),fill=col)
text(46,24,'Joined carrier  |  model identification plate',39,bold=True);text(46,87,'Native ray-traced views at left. Right: true board XY, viewed from above on both sides; labels identify dimensional proxies, not verified vendor solids.',19)
bounds=b.GetBoardEdgesBoundingBox();x0=bounds.GetLeft()/1e6;y0=bounds.GetTop()/1e6;poly=k.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(poly,False);p=poly.Outline(0);outer=[(p.CPoint(i).x/1e6,p.CPoint(i).y/1e6) for i in range(p.PointCount())];fr={p.GetReference():p for p in b.GetFootprints()}; rows=[]
# Labels must be read from the frozen PCB, not the legacy generator's default 3 mm bodies.
NAMES={r:Path(m.m_Filename).name.removesuffix('-envelope.step') for r,fp in fr.items() for m in fp.Models() if '/mechanical/' in m.m_Filename}
for ref,fp in sorted(fr.items()):
 paths=[m.m_Filename for m in fp.Models()];st='proxy' if any('/mechanical/' in p for p in paths) else 'library' if any(Path(p.replace('${KICAD10_3DMODEL_DIR}','/usr/share/kicad/3dmodels').replace('${KIPRJMOD}',str(D))).is_file() for p in paths) else 'missing-file' if paths else 'no-model';rows.append((ref,fp.GetFPIDAsString(),st,';'.join(paths)))
with (R/'models.csv').open('w')as out:w=csv.writer(out,lineterminator='\n');w.writerow(['ref','footprint','resolution','paths']);w.writerows(rows)
for idx,(s,base_y) in enumerate([('top',150),('bottom',620)]):
 pic=Image.open(R/(s+'.png')).convert('RGB');pic.thumbnail((505,417));im.paste(pic,(48,base_y+34));text(50,base_y-3,s.upper()+' — native CAD',22,bold=True)
 def point(x,y):return (565+2.82*(x-x0),base_y+38+2.82*(y-y0))
 draw.polygon([point(*a)for a in outer],fill='#dce8df',outline='#354e43',width=2);text(565,base_y-2,'PROXY LOCATIONS (top datum)',17,bold=True)
 refs=sorted(r for r in NAMES if fr[r].IsFlipped()==bool(idx) or r=='MODULE1' and idx);refs=[r for r in refs if not(r=='MODULE1' and not idx)]
 for i,r in enumerate(refs):
  fp=fr[r];x,y=point(fp.GetX()/1e6,fp.GetY()/1e6);yy=base_y+47+i*39;xx=1032;draw.line([(x,y),(x+10,y),(xx-16,yy+12)],fill='#a45c1f',width=2);draw.ellipse((x-4,y-4,x+4,y+4),fill='#ca4b1f');text(xx,yy,f'{r}  {NAMES[r]}',20,bold=True);text(1415,yy,'manufacturer envelope',16,'#774e36')
sha=hashlib.sha256((D/'tidyboard.kicad_pcb').read_bytes()).hexdigest();text(48,1080,'PCB SHA-256: '+sha,19);im.save(R/'proxy-key.png');print(dict(collections.Counter(row[2] for row in rows)))
