#!/usr/bin/env python3
"""Draw a public CAD placement map from scalar site data; optional private populated comparison."""
from pathlib import Path
import argparse,json,math
from PIL import Image,ImageDraw,ImageFont,ImageColor,ImageOps
D=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('data',type=Path);ap.add_argument('out',type=Path);ap.add_argument('--photos',type=Path);ap.add_argument('--private-out',type=Path);args=ap.parse_args();data=json.loads(args.data.read_text());s=data['summary'];lg=data['legend'];W,H=2340,1280
ink='#192c39';muted='#465c66';bg='#f5f3eb';board='#e1e5df';white='#ffffff';im=Image.new('RGB',(W,H),bg);g=ImageDraw.Draw(im);fonts={}
def font(size,b=False):
 key=size,b
 if key not in fonts:fonts[key]=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',size)
 return fonts[key]
def txt(x,y,t,size=22,c=ink,b=False,anchor=None):g.text((x,y),str(t),font=font(size,b),fill=c,anchor=anchor)
def blend(a,b,f):return tuple(round(x*(1-f)+y*f) for x,y in zip(ImageColor.getrgb(a),ImageColor.getrgb(b)))
def panel(x,y,w,h):g.rounded_rectangle((x,y,x+w,y+h),radius=24,fill='#fffef9',outline='#d4d8ce',width=2)
# Bind the decision callout to the actual retained native revision, not an input filename.
retained=(s['board_sha256']=='fc8a07c546285d876cad1a3d0f1eba0ed5c3009cfdfbfa03d3549a4eac1c081a')
header='#173446';g.rectangle((0,0,W,145),fill=header);txt(43,18,'SELECTED BOARD   /   K301 RETAINED   /   NO OUTLINE CHANGE' if retained else 'TIDYBOARD   /   LAYOUT STUDY',22,'#8ed8c5',True);txt(43,51,'Where the board space goes',53,white,True);txt(1418,42,'91.7 × 98.7 mm     •     6 copper layers',31,white,True);txt(1418,88,f"{s['fitted']} mounted references, including CM5     |     PCB {s['board_sha256'][:12]}",20,'#c7dadb')
minx,miny,maxx,maxy=s['board_bounds'];top_y=285;scale=7.65
for which,x0 in [('top',37),('bottom',805)]:
 panel(x0,169,746,969);txt(x0+21,187,'01   COMPONENT SIDE' if which=='top' else '02   MODULE SIDE',31,ink,True);txt(x0+22,236,'Looking down on top' if which=='top' else 'Looking at underside • left/right mirrored',19,muted)
 def pt(x,y):return x0+23+((x-minx) if which=='top' else (maxx-x))*scale,top_y+(y-miny)*scale
 def drawpoly(rings,fill,edge,sw=1):
  for paths in rings:
   for i,ring in enumerate(paths):
    poly=[pt(x,y) for x,y in ring];g.polygon(poly,fill=fill if not i else board);g.line(poly,fill=edge,width=sw,joint='curve')
 drawpoly(data['outline'],board,'#495e65',3)
 pts=[(r,p) for r,p in data['parts'].items() if p['side']==which];pts.sort(key=lambda v:-v[1]['site_mm2'])
 for r,p in pts:
  c=lg[p['section']][1];drawpoly(p['rings'],blend(c,'#ffffff',.63) if r=='MODULE1' else c,blend(c,'#000000',.32),2 if r=='MODULE1' else 1)
 if retained and which=='top':
  # White/ink contour traces the actual K301 site, not an extra keepout or new cutting line.
  for paths in data['parts']['K301']['rings']:
   pts_ring=[pt(x,y) for x,y in paths[0]];g.line(pts_ring,fill=white,width=5,joint='curve');g.line(pts_ring,fill=ink,width=2,joint='curve')
 for r,xy in data['posts'].items():
  for x,y in xy:
   u,v=pt(x,y);rad=1.35*scale if r=='MODULE1' else 1.6*scale;g.ellipse((u-rad,v-rad,u+rad,v+rad),fill='#fffef9',outline='#727d7b',width=2)
 placed=[]
 for r,p in pts:
  if p['site_mm2']<59 or r in ('CN1','CN2'):continue
  a,b,c,d=p['bounds'];u,v=pt((a+c)/2,(b+d)/2)
  if r=='MODULE1':u,v=pt((a+c)/2,b+3.3)
  elif r=='F201':pass
  st='CM5 module' if r=='MODULE1' else r;size=19 if r=='MODULE1' else 16;ww=g.textlength(st,font=font(size,True))+7;hh=size+6
  if any(abs(u-i)<(ww+k)/2+1 and abs(v-j)<(hh+l)/2+1 for i,j,k,l in placed):continue
  placed.append((u,v,ww,hh));g.rounded_rectangle((u-ww/2,v-hh/2,u+ww/2,v+hh/2),3,fill='#f8faf3');txt(u,v,st,size,ink,True,'mm')
 u,v=pt(minx+2 if which=='top' else maxx-2,maxy+3.7);g.line((u,v,u+10*scale,v),fill=ink,width=4);txt(u+10*scale+10,v,'10 mm',17,muted,False,'lm');
 txt(x0+24,1081,f"{s['face_occupied_mm2'][which]:,.0f} mm² covered   /   {s['face_percent'][which]:.1f}% of this face",23,ink,True)
panel(1574,169,730,969);txt(1602,191,'03   FUNCTIONAL AREA',33,ink,True);txt(1603,243,'Top + underside footprints • mm² per section',20,muted)
for i,row in enumerate(data['sections']):
 y=303+i*69;key=row['id'];label,c=lg[key];txt(1603,y,f'{key}',20,c,True);txt(1640,y,label,21,ink,True);txt(2275,y+1,f"{row['gross_face_mm2']:,.0f}",22,ink,True,'ra');g.rounded_rectangle((1640,y+33,1640+max(3,round(570*row['gross_face_mm2']/2200)),y+41),4,fill=c)
txt(1604,1073,'CM5 overlaps low-profile parts on the underside.',19,muted);txt(1604,1100,'Rows are not additive across those overlaps.',19,muted)
g.line((38,1163,W-38,1163),fill='#becac4',width=2);txt(42,1180,'Measurement: fitted-body XY box ∪ native courtyard, clipped to the outline; union within each section and face.',23,ink,True);txt(42,1224,'Gray is not automatically usable: it includes routing, power copper, thermal spreading, screw clearance and connector handling space. White circles are mounting bores.',20,muted)
args.out.parent.mkdir(parents=True,exist_ok=True);im.save(args.out)
if args.photos:
 if not args.private_out:raise SystemExit('Specify a private output for vendor-model images')
 bw,bh=1840,1420;pic=Image.new('RGB',(bw,bh),'#182d3a');dg=ImageDraw.Draw(pic);dg.text((36,18),'TIDYBOARD   /   FITTED ASSEMBLY + FUNCTION MAP',font=font(38,True),fill=white);dg.text((38,75),f"Top at left   •   Underside at right   •   {s['fitted']-1} board parts plus installed CM5R5   •   {'Pre-ECO reference' if 'F201' in data['parts'] else 'Harness-fused variant'}",font=font(23),fill='#c0dde0')
 for i,(side,cap) in enumerate([('top','TOP'),('bottom','UNDERSIDE WITH CM5')]):
  raw=Image.open(args.photos/(side+'-angle.png')).convert('RGB');raw=raw.crop((0,max(48,raw.width//31),raw.width,raw.height));raw.thumbnail((887,585));x=25+i*910;pic.paste(raw,(x+(887-raw.width)//2,130));dg.text((x+8,146+raw.height),cap,font=font(21,True),fill='#e0eeed')
 scaled=im.copy();scaled.thumbnail((1300,710));pic.paste(scaled,((bw-scaled.width)//2,695));args.private_out.parent.mkdir(parents=True,exist_ok=True);pic.save(args.private_out,quality=94)
