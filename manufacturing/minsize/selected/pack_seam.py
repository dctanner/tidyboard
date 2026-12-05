#!/usr/bin/env python3
"""Shorten the battery tongue by walking a seam between charger and protector.
Consumes the frozen integrated ECO, not the obsolete compact compose recipe.
Coordinates in KiCad native mm axes; never scale lands or traces.
"""
import argparse,hashlib
from pathlib import Path
import pcbnew as p
SHA='e656a7641136cfeb9025fd981d568a6fb7998ae7cdbdfac5dbbdd6bee0d2f675'
def run(src,dst,delta,taps):
 assert hashlib.sha256(src.read_bytes()).hexdigest()==SHA
 b=p.LoadBoard(str(src));mm=p.FromMM;vec=p.VECTOR2I
 def shift(pt):
  x,y=pt.x,pt.y
  seam=223 if y<mm(175) else 211
  dx=delta if x>mm(seam) else 0
  dy=0
  # Keep the probe plug clear of the charger; work the fuse down past the relay.
  if dx and mm(223)<x<mm(242) and mm(131)<y<=mm(142.2): dx=min(dx,4.4 if delta>=17 else 5)
  if dx and mm(210)<x<mm(231) and mm(183)<=y<mm(197): dy=min(7,max(0,delta-6))
  if delta>=17 and y>=mm(180) and dx:dx=15
  return vec(x-mm(dx),y+mm(dy))
 def outline(pt):
  if taps and pt.x in (mm(208.5),mm(263)) and pt.y==mm(130):pt=vec(pt.x,mm(124.4 if delta>=17 else 125.4))
  if taps and pt.x==mm(263):return vec(mm(256-delta),pt.y)
  pt=shift(pt)
  return vec(pt.x,mm(210.25) if pt.y==mm(213.5) else pt.y)
 for f in b.GetFootprints():
  a=f.GetPosition();f.Move(shift(a)-a)
  if taps:
   ref=f.GetReference()
   if ref=='J202':f.Rotate(f.GetPosition(),p.EDA_ANGLE(90,p.DEGREES_T));f.SetPosition(vec(mm(250-delta),mm(130)))
   if ref in ('H1','H3'):
    x,y=((211.5,204) if ref=='H1' else (215.5,128.1)) if delta>=17 else (252-delta,204 if ref=='H1' else 139)
    f.SetPosition(vec(mm(x),mm(y)))
 for t in b.GetTracks():
  a,e=t.GetStart(),t.GetEnd()
  if isinstance(t,p.PCB_VIA): t.SetPosition(shift(a))
  else: t.SetStart(shift(a));t.SetEnd(shift(e))
 for d in b.GetDrawings():
  if isinstance(d,p.PCB_TEXT):
   a=d.GetPosition();d.Move(shift(a)-a)
   text=d.GetText()
   if text.startswith('J401 CHG'): d.SetPosition(vec(mm(217.5),mm(132)))
   if taps:
    if text.startswith('J202 3S'):d.SetPosition(vec(mm(216),mm(127.8)))
    if text=='J202:1':d.SetPosition(vec(mm(250-delta),mm(133.9)))
    if text.startswith('J203 PROBES'):d.SetTextAngle(p.EDA_ANGLE(0,p.DEGREES_T));d.SetPosition(vec(mm(227.25 if delta>=17 else 230),mm(144.2)))
    if delta>=17:
     if text.startswith('J401 CHG'):d.SetPosition(vec(mm(202),mm(144.75)))
     if text.startswith('J202 3S'):d.SetTextAngle(p.EDA_ANGLE(90,p.DEGREES_T));d.SetPosition(vec(mm(253.6-delta),mm(140)))
  elif isinstance(d,p.PCB_SHAPE) and d.GetShape()==p.SHAPE_T_SEGMENT:
   a,e=d.GetStart(),d.GetEnd();d.SetStart(outline(a));d.SetEnd(outline(e))
 for z in b.Zones():
  poly=z.Outline()
  for j in range(poly.OutlineCount()):
   c=poly.Outline(j)
   for i in range(c.PointCount()): c.SetPoint(i,outline(c.CPoint(i)))
 if delta>6:
  from pack_seam_route import route
  route(b,delta,taps)
 b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(dst),b)
if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('src',type=Path);ap.add_argument('dst',type=Path);ap.add_argument('--delta',type=float,default=19.0);ap.add_argument('--taps',action=argparse.BooleanOptionalAction,default=True);a=ap.parse_args();run(a.src,a.dst,a.delta,a.taps)
