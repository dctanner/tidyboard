"""Select an actual measured X2 section class, then recompute conditional odd-mode fields on the named 8L card. Do not fill missing launches with ideal lines."""
import json,sys,math,collections
from pathlib import Path
import numpy as np,shapely as sh
D=Path(__file__).resolve().parent; R=D.parents[2];sys.path[:0]=[str(R/'manufacturing/si'),str(R/'manufacturing/size25')];from artwork import layer
from field8 import solve
from fabstack import native,files,one,sha
B,W=map(Path,sys.argv[1:3]);C=W/'films';skin=native(B);assert skin['name']=='JLC08161H-3313' and skin['dielectric_mm'][-1]==.0994 and skin['copper_mm'][-1]==.035;files(C,8);j=json.loads((W/'cam.json').read_text());assert j['source_sha256']==sha(B);g,_,lines=layer(C,'gbl');ref=layer(C,'g6')[0]['GND'];P='USB31_TX_P';N='USB31_TX_N';plus=lines[P];minus=sh.union_all([s for s,w in lines[N]]);other=sh.union_all([v for n,v in g.items() if n not in [P,N]]);hist=collections.Counter();samples=[]
for line,width in plus:
 assert width==.142;steps=max(1,math.ceil(line.length/.075));dl=line.length/steps;pts=sh.line_interpolate_point(line,(np.arange(steps)+.5)*dl);pair_pitch=sh.distance(pts,minus);sides=sh.distance(pts,other)-width/2;ground=sh.intersects(pts,ref)
 for d,c,gr in zip(pair_pitch,sides,ground):
  if gr and c>=.50:hist[round(d,3)]+=dl
  samples.append((d,c,gr,dl))
pitch=hist.most_common(1)[0][0];assert .18<pitch<.6;matched=sum(dl for p,c,h,dl in samples if abs(p-pitch)<.01 and c>=.50 and h);corners=[]
# Side parameter is a test fixture boundary, NOT a fitted lateral boundary of all local structures.
for w,t,h,dk,step in [(0,.016,1,1,.005),(0,.016,1,1,.0025),(-.015,.024,1.05,.97,.005),(.015,.008,.95,1.03,.005)]:
 corners.append(dict(etch_mm=w,taper_mm=t,hscale=h,Dkscale=dk,mesh_mm=step,assumed_sym_side_gap_mm=.50,Zdiff_ohm=solve('outer',.142,pitch,.5,w,t,step,h,dk,2)))
o=dict(board_sha256=sha(B),lamination=skin,net=P,mate=N,layer='L8',reference='L7 GND',film_sha256=sha(one(C,'*.gbl')),reference_film_sha256=sha(one(C,'*.g6')),width_mm=.142,mode_center_pitch_mm=pitch,mode_edge_gap_mm=pitch-.142,eligible_length_mm=matched,total_positive_mm=sum(x[-1] for x in samples),corners=corners,limit='Symmetric nominal local 2D sections, not measured impedance or a complete 90 ohm link. Nearest mate, >=0.50 mm foreign copper clearance and projected named GND do not prove a contiguous driven return. Etch / Dk / h corners illustrative, loss/launch/lot unknown. No inaccessible routes credited.');(W/'coupon.json').write_text(json.dumps(o,indent=1)+'\n');print(pitch,matched,[round(v['Zdiff_ohm'],3) for v in corners])
