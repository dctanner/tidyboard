#!/usr/bin/env python3
"""Inspection only. Same fixture assumptions and search family for every board.
Area-only upper capacity bound, achieved regular-array placements; no nesting optimum claim.
No milling/drill or breakaway files are emitted. All axes are KiCad mm.
"""
import argparse,json,math,itertools,hashlib
from pathlib import Path
import pcbnew as k
from shapely import box,union_all
from shapely.affinity import translate,rotate
from minimize import boardpoly,rectangle

def near0(g):
 x,y,*_=g.bounds;return translate(g,-x,-y)
def dims(g):
 x,y,X,Y=g.bounds;return X-x,Y-y

def envelope(b):
 board=boardpoly(b)
 # At panelized assembly no interpenetrating ports even if the plated board is smaller. Include both faces; do not reserve *plug sweeps* while UNMATED in the fixture.
 ext=[rectangle(f.GetBoundingBox(False,False)) for f in b.GetFootprints() if not f.IsDNP()];return board,union_all([board,*ext])

def pairs(g,gap,step):
 """Non-intersecting 180-degree pairs on discrete offsets. Search from EACH of four sides, not just bbox packing. Use exact geometry distance before accepting. AABB tiles enforce adjacent-cell separation."""
 a=near0(g);w,h=dims(a);b=near0(rotate(a,180,origin=(0,0)));opts=[]
 for sideways in (False,True):
  L,K=(w,h) if sideways else (h,w)
  for j in range(-int(K/step),int(K/step)+1):
   cross=j*step
   def pos(d):return (d,cross) if sideways else (cross,d)
   # Decrease separation continuously from outside; stop on first contact. Bounded, not a global no-fit polygon solver.
   hi=L+gap+.01;d=hi-step
   while d>=-1e-9 and a.distance(translate(b,*pos(d)))>=gap+.002: hi=d;d-=step
   lo=max(0,d)
   for _ in range(8):
    mid=(lo+hi)/2
    if a.distance(translate(b,*pos(mid)))>=gap+.002:hi=mid
    else:lo=mid
   dx,dy=pos(hi);other=translate(b,dx,dy);assert a.distance(other)>=gap-.000001
   opts.append((w+abs(dx),h+abs(dy),dx,dy))
 return opts

def layout_candidates(g,gap,step):
 opts=[]
 for angle in (0,90):
  p=near0(rotate(g,angle,origin=(0,0)));w,h=dims(p);opts.append((w,h,angle,None,None,1))
  for W,H,dx,dy in pairs(p,gap,step):opts.append((W,H,angle,dx,dy,2))
 return opts

def bench(path,panels,gap=2.5,rail=5,coupon=12,step=3):
 b=k.LoadBoard(str(path.resolve()));pcb,g=envelope(b);raw=dims(pcb);size=dims(g);opts=layout_candidates(g,gap,step);out=[]
 for W,H in panels:
  aw,ah=W-2*rail,H-2*rail-coupon;assert min(aw,ah)>0
  for method,n in [('rectangular-grid',1),('best-grid-or-180deg-pair',2)]:
   choices=[]
   for w,h,a,dx,dy,num in opts:
    if num>n:continue
    nx,ny=math.floor((aw+gap)/(w+gap)),math.floor((ah+gap)/(h+gap));count=num*nx*ny
    if count:choices.append((-count,(w+gap)*(h+gap)/num,num,w,h,a,dx,dy,nx,ny))
   if not choices:out.append(dict(panel_mm=[W,H],method=method,achieved=0));continue
   neg,cellarea,num,w,h,a,dx,dy,nx,ny=min(choices);count=-neg
   # Prove placements, not just area arithmetic. Cell bounding boxes alone suffice for gaps ACROSS cells; also check every physical pair explicitly.
   poses=[];polys=[];p0=near0(rotate(g,a,origin=(0,0)));p1=near0(rotate(g,a+180,origin=(0,0)))
   for i,j in itertools.product(range(nx),range(ny)):
    x=rail+i*(w+gap)-min(0,dx or 0);y=rail+j*(h+gap)-min(0,dy or 0)
    for pp,xx,yy,aa in [(p0,x,y,a)]+([(p1,x+dx,y+dy,(a+180)%360)] if num==2 else []):
     q=translate(pp,xx,yy);assert box(rail-1e-7,rail-1e-7,W-rail+1e-7,H-rail-coupon+1e-7).covers(q);assert all(o.distance(q)>=gap-1e-6 for o in polys);polys.append(q);poses.append([aa,round(xx,5),round(yy,5)])
   out.append(dict(panel_mm=[W,H],method=method,achieved=count,area_only_capacity_upper=math.floor(aw*ah/pcb.area),occupied_cell_mm=[round(w,4),round(h,4)],array_pitch_mm=[round(w+gap,4),round(h+gap,4)],pcbs_per_cell=num,mm2_per_unit_repeated_cell=round(cellarea,2),material_util_pct=round(100*count*pcb.area/(W*H),3),panels_for_qty={q:math.ceil(q/count)for q in (5,25,100)},poses_deg_lower_left_mm=poses))
 return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),actual_box_mm=raw,assembled_bbox_mm=size,actual_area_mm2=pcb.area,nominal_route_per_board_mm=pcb.length,settings=dict(route_channel_mm=gap,rails_each_side_mm=rail,additional_top_coupon_band_mm=coupon,search_step_mm=step),panels=out)
if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('boards',nargs='+',type=Path);ap.add_argument('--panel',action='append',help='WxH mm');args=ap.parse_args();panels=[tuple(map(float,s.lower().split('x'))) for s in (args.panel or ['250x250','350x450','460x610'])];print(json.dumps([bench(p,panels) for p in args.boards],indent=2))
