"""Raster search for a mechanically plausible top-face U941 near the actual U500 PTH, with real copper blocking lands. Inspection search only."""
import pcbnew as k,sys,math
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
from scipy.ndimage import distance_transform_edt as edt
D=Path(__file__).resolve().parent;R=D.parents[1];b=k.LoadBoard(str(R/'hardware/mobile7-candidate/tidyboard.kicad_pcb'));shunt='--shunt' in sys.argv;u=k.FootprintLoad('/usr/share/kicad/footprints/Resistor_SMD.pretty','R_Shunt_Vishay_WSK2512_6332Metric_T2.66mm') if shunt else b.FindFootprintByReference('U941');back='--back' in sys.argv;L=k.B_Cu if back else k.F_Cu;CY=k.B_CrtYd if back else k.F_CrtYd
if back:u.Flip(u.GetPosition(),k.FLIP_DIRECTION_LEFT_RIGHT)
step=.05;X,Y=124,113;w,h=900,850;xy=lambda p:(p.x/1e6,p.y/1e6);idx=lambda p:(round((p[0]-X)/step),round((p[1]-Y)/step));im=Image.new('L',(w,h),255);cm=im.copy();dr=ImageDraw.Draw(im);dc=ImageDraw.Draw(cm)
def polygon(draw,s):
 for i in range(s.OutlineCount()):draw.polygon([idx(xy(p)) for p in s.COutline(i).CPoints()],fill=0)
for f in b.GetFootprints():
 if f.IsFlipped()==back:polygon(dc,f.GetCourtyard(CY));
 for p in f.Pads():
  if p.IsOnLayer(L):polygon(dr,p.GetEffectivePolygon(L,k.ERROR_OUTSIDE))
immutable=im.copy()
for t in b.GetTracks():
 if not t.IsOnLayer(L):continue
 p=k.SHAPE_POLY_SET();t.TransformShapeToPolygon(p,L,0,5000,k.ERROR_OUTSIDE);polygon(dr,p)
 if any(n in t.GetNetname().upper() for n in ('USB','HDMI','PCIE','CSI','DSI')):polygon(ImageDraw.Draw(immutable),p)
for z in b.Zones():
 if z.GetIsRuleArea() and z.GetLayerSet().Contains(L) and z.GetDoNotAllowFootprints():polygon(dc,z.Outline())
# Pad rectangle obstacles, actual copper keep ~0.20mm. Courtyard envelope features at poses.
a=np.asarray(im);c=np.asarray(cm); integral=lambda m:np.pad((m==0).cumsum(axis=0,dtype='int64').cumsum(axis=1,dtype='int64'),((1,0),(1,0)));I=integral(a);J=integral(c);IM=integral(np.asarray(immutable));gx,gy=np.meshgrid(np.arange(128,164,.125),np.arange(117,150,.125));
def hit(j,x,y,hx,hy):
 x0=np.floor((x-hx-X)/step).astype(int);x1=np.ceil((x+hx-X)/step).astype(int)+1;y0=np.floor((y-hy-Y)/step).astype(int);y1=np.ceil((y+hy-Y)/step).astype(int)+1;return j[y1,x1]-j[y0,x1]-j[y1,x0]+j[y0,x0]
res=[]
for ang in (0,90,180,270):
 u.SetOrientationDegrees(ang);bx=u.GetCourtyard(CY).BBox();ctr=xy(u.GetPosition());dx=(bx.GetCenter().x/1e6-ctr[0]);dy=(bx.GetCenter().y/1e6-ctr[1]);ok=hit(J,gx+dx,gy+dy,bx.GetWidth()/2e6,bx.GetHeight()/2e6)==0
 print('court free',ang,ok.sum(),flush=True)
 issues=np.zeros(ok.shape);cs=ok.copy()
 for p in u.Pads():
  box=p.GetBoundingBox();px,py=xy(p.GetPosition());cl=hit(I,gx+px-ctr[0],gy+py-ctr[1],box.GetWidth()/2e6+.20,box.GetHeight()/2e6+.20)==0;issues+=~cl;ok &= cl;cs &= hit(IM,gx+px-ctr[0],gy+py-ctr[1],box.GetWidth()/2e6+.20,box.GetHeight()/2e6+.20)==0
 print('free pads',int(issues[cs].min(initial=99)),'occupied area',round((a==0).mean(),3),flush=True)
 def delta(n):x,y=xy(u.FindPadByNumber(str(n)).GetPosition());return gx+x-ctr[0],gy+y-ctr[1]
 x,y=delta(1 if shunt else 19);xo,yo=delta(4 if shunt else 2);dist=np.hypot(x-147.415,y-134.225)+np.hypot(xo-144.715,yo-134.225);dist+=issues*1.5;dist[~cs]=1e4
 for j in np.argsort(dist,axis=None)[:2]:i,k0=np.unravel_index(j,gx.shape);res.append((round(float(dist[i,k0]),3),int(issues[i,k0]),ang,round(float(gx[i,k0]),3),round(float(gy[i,k0]),3)))
print(sorted(res));
