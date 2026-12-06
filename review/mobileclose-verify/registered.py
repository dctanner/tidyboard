"""Distributable native service drawings -- no catalog pixels or vendor STEP B-reps. Flip X for underside. Supplied private fitted photo-style views are a separate check."""
import sys,json,hashlib,csv
from pathlib import Path
import pcbnew as k
from PIL import Image,ImageDraw,ImageFont
D=Path(__file__).resolve().parent;H=D.parents[1]/'hardware/mobileclose-verify';B=H/'tidyboard.kicad_pcb';b=k.LoadBoard(str(B));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();reg=json.load(open(sys.argv[1]));assert reg['board_sha256']==sha(B);dest=D/'views';dest.mkdir(exist_ok=True);pops={x['ref']:x for x in csv.DictReader(open(H/'population.csv'))};outline=reg['outline']['perimeter_xy_mm'];boxes=reg['outline']['bounds_mm'];manifest={};font=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',n);xy=lambda p:(p.x/1e6,p.y/1e6)
for face,layer in [('top',k.F_Cu),('bottom',k.B_Cu)]:
 im=Image.new('RGB',(1800,1630),'#132530');d=ImageDraw.Draw(im);xmin,ymin,xmax,ymax=boxes;project=lambda x,y:(round(42+13*((x-xmin) if face=='top' else (xmax-x))),round(104+13*(y-ymin)));point=lambda p:project(*xy(p));d.polygon([project(*v) for v in outline],fill='#174a43',outline='#95c6ae',width=3)
 for f in b.GetFootprints():
  r=f.GetReference();pop=pops.get(r,{});h=f.GetBoundingBox(False,False);a=point(h.GetOrigin());q=point(h.GetEnd());bb=(min(a[0],q[0]),min(a[1],q[1]),max(a[0],q[0]),max(a[1],q[1]));
  if f.GetLayer()!=layer:continue
  group='monitor' if r in ('U970','U971','R970','R971','C970','C971') else 'governor' if r[-3:] in [str(i)for i in range(940,953)] else 'legacy';fill={'governor':'#80462f','monitor':'#434a82','legacy':'#295852'}[group];d.rectangle(bb,fill=fill,outline='#709086',width=1)
 for f in b.GetFootprints():
  for p in f.Pads():
   if not p.IsOnLayer(layer):continue
   poly=p.GetEffectivePolygon(layer,k.ERROR_OUTSIDE)
   for s in range(poly.OutlineCount()):
    pts=[point(v)for v in poly.COutline(s).CPoints()];
    if len(pts)>=3:d.polygon(pts,fill='#ac9a61' if p.GetDrillSize().x else '#baba9b')
   if p.GetDrillSize().x:
    x,y=point(p.GetPosition());r=max(1,p.GetDrillSize().x*13/2e6);d.ellipse((x-r,y-r,x+r,y+r),fill='#192b33')
 cols={'SAF_SCL':'#f9ca5b','SAF_SDA':'#76d6ff'}
 for t in b.GetTracks():
  if t.GetNetname() not in cols:continue
  a=point(t.GetStart());q=point(t.GetEnd());c=cols[t.GetNetname()];
  if isinstance(t,k.PCB_VIA):d.ellipse((a[0]-3,a[1]-3,a[0]+3,a[1]+3),outline=c,width=2)
  elif t.GetLayer()==layer:d.line((a,q),fill=c,width=3)
  else:d.line((a,q),fill='#7c8673',width=1)
 labs=['U940','R970','U970','J940','J201','K301','J800','U635','J611','J530','J610','U500','U510','SW900','R934','U941','U971','R971','R930','CN1','CN2'];display=[(r,b.FindFootprintByReference(r))for r in labs];display=[(r,f)for r,f in display if f.GetLayer()==layer];
 for j,(r,f) in enumerate(display,1):
  x,y=point(f.GetPosition());d.ellipse((x-13,y-13,x+13,y+13),fill='#132530',outline='white');d.text((x,y),str(j),font=font(15),anchor='mm',fill='white');d.text((1530,168+35*j),f'{j:2}. {r}',font=font(23),fill='white')
 d.text((42,20),f'VERIFY | {face.upper()}   native land and service registration  •  {sha(B)[:16]}',font=font(34),fill='white');d.text((1530,124),'Face references',font=font(25),fill='#ebbe66');d.text((42,1550),'13 px/mm • orange: governor   violet: dual current monitor   blue/yellow: private bus on this face (gray: other layers)',font=font(22),fill='white');d.text((42,1585),'Pads and projected footprint extents, not vendor body clearance. INSPECTION ONLY – NO FABRICATION / MOTION.',font=font(21),fill='#ebbe66');p=dest/('service-'+face+'.png');im.save(p);manifest[p.name]=sha(p)
(dest/'service-registration.json').write_text(json.dumps(dict(board_sha256=sha(B),scale_px_mm=13,origin_px=[42,104],bounds_mm=boxes,mirror='bottom X only',images=manifest),indent=1)+'\n')
